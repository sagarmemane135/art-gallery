import re

from django.core import mail
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.accounts.models import CustomerAddress, CustomerProfile, User
from apps.accounts.services import make_email_verification_token, save_customer_address


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class M2AccountsIntegrationTests(TestCase):
    def setUp(self) -> None:
        cache.clear()
        self.password = "GalleryPass!2026"

    def _register_payload(self, email: str = "ananya@example.com") -> dict[str, str]:
        return {
            "email": email,
            "display_name": "Ananya Deshmukh",
            "phone_number": "+91 9876543210",
            "whatsapp_number": "+91 9876543210",
            "password1": self.password,
            "password2": self.password,
        }

    def test_registration_requires_email_verification_before_login(self) -> None:
        response = self.client.post(
            reverse("accounts:register"),
            data=self._register_payload("  Ananya@Example.com  "),
        )
        self.assertRedirects(response, reverse("accounts:verification_sent"))

        user = User.objects.get(email="ananya@example.com")
        self.assertFalse(user.email_verified)
        self.assertEqual(user.profile.display_name, "Ananya Deshmukh")
        self.assertEqual(user.profile.phone_number, "+91 9876543210")
        self.assertEqual(user.profile.whatsapp_number, "+91 9876543210")
        self.assertEqual(len(mail.outbox), 1)

        # Unverified customer cannot sign in
        login_resp = self.client.post(
            reverse("accounts:login"),
            data={"email": "ananya@example.com", "password": self.password},
        )
        self.assertEqual(login_resp.status_code, 200)
        self.assertContains(login_resp, "Please verify your email address")
        self.assertNotIn("_auth_user_id", self.client.session)

        # Extract verification path from email and verify
        match = re.search(r"(/accounts/verify-email/[^\s]+)", mail.outbox[0].body)
        self.assertIsNotNone(match)
        verify_resp = self.client.get(match.group(1))
        self.assertRedirects(verify_resp, reverse("accounts:login"))

        user.refresh_from_db()
        self.assertTrue(user.email_verified)

        # Now login succeeds
        login_ok = self.client.post(
            reverse("accounts:login"),
            data={"email": "ANANYA@EXAMPLE.COM", "password": self.password},
        )
        self.assertRedirects(login_ok, reverse("accounts:profile"))
        self.assertIn("_auth_user_id", self.client.session)

    def test_disposable_email_rejected_on_registration(self) -> None:
        response = self.client.post(
            reverse("accounts:register"),
            data=self._register_payload("quick@mailinator.com"),
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Disposable or temporary email addresses are not permitted")
        self.assertFalse(User.objects.filter(email="quick@mailinator.com").exists())
        self.assertEqual(len(mail.outbox), 0)

    def test_duplicate_email_case_insensitive_rejected(self) -> None:
        User.objects.create_user(email="existing@example.com", password=self.password)
        response = self.client.post(
            reverse("accounts:register"),
            data=self._register_payload("EXISTING@example.com"),
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "already exists")

    def test_tampered_verification_token_rejected(self) -> None:
        user = User.objects.create_user(
            email="tamper@example.com",
            password=self.password,
            email_verified=False,
        )
        uidb64, token = make_email_verification_token(user)
        resp = self.client.get(
            reverse("accounts:verify_email", kwargs={"uidb64": uidb64, "token": f"{token}x"})
        )
        self.assertRedirects(resp, reverse("accounts:resend_verification"))
        user.refresh_from_db()
        self.assertFalse(user.email_verified)

    def test_resend_verification_sends_email_only_for_unverified_account(self) -> None:
        User.objects.create_user(
            email="pending@example.com",
            password=self.password,
            email_verified=False,
        )
        resp = self.client.post(
            reverse("accounts:resend_verification"),
            data={"email": "pending@example.com"},
        )
        self.assertRedirects(resp, reverse("accounts:verification_sent"))
        self.assertEqual(len(mail.outbox), 1)

        # Unknown email gives same redirect without sending mail
        resp_unknown = self.client.post(
            reverse("accounts:resend_verification"),
            data={"email": "nobody@example.com"},
        )
        self.assertRedirects(resp_unknown, reverse("accounts:verification_sent"))
        self.assertEqual(len(mail.outbox), 1)

    def test_logout_requires_post(self) -> None:
        user = User.objects.create_user(
            email="logout@example.com",
            password=self.password,
            email_verified=True,
        )
        self.client.force_login(user)
        get_resp = self.client.get(reverse("accounts:logout"))
        self.assertEqual(get_resp.status_code, 405)
        post_resp = self.client.post(reverse("accounts:logout"))
        self.assertRedirects(post_resp, reverse("core:home"))

    def test_profile_and_multiple_addresses_crud_and_idor_protection(self) -> None:
        alice = User.objects.create_user(
            email="alice@example.com",
            password=self.password,
            email_verified=True,
        )
        alice_profile = CustomerProfile.objects.create(user=alice, display_name="Alice")
        bob = User.objects.create_user(
            email="bob@example.com",
            password=self.password,
            email_verified=True,
        )
        bob_profile = CustomerProfile.objects.create(user=bob, display_name="Bob")

        bob_addr = save_customer_address(
            profile=bob_profile,
            address=CustomerAddress(
                recipient_name="Bob Private",
                address_line_1="99 Secret Lane",
                city="Mumbai",
                state="Maharashtra",
                postal_code="400001",
            ),
        )

        # Anonymous redirected from profile and addresses
        self.assertEqual(self.client.get(reverse("accounts:profile")).status_code, 302)
        self.assertEqual(self.client.get(reverse("accounts:address_list")).status_code, 302)

        # Sign in as Alice
        self.client.force_login(alice)

        # Profile update
        prof_resp = self.client.post(
            reverse("accounts:profile"),
            data={
                "display_name": "Alice K",
                "phone_number": "9876543210",
                "whatsapp_number": "",
            },
        )
        self.assertRedirects(prof_resp, reverse("accounts:profile"))
        alice_profile.refresh_from_db()
        self.assertEqual(alice_profile.display_name, "Alice K")

        # Create two addresses for Alice
        create_1 = self.client.post(
            reverse("accounts:address_create"),
            data={
                "recipient_name": "Alice Home",
                "address_line_1": "10 FC Road",
                "address_line_2": "",
                "landmark": "Near Park",
                "city": "Pune",
                "state": "Maharashtra",
                "postal_code": "411004",
                "is_default": "",
            },
        )
        self.assertRedirects(create_1, reverse("accounts:address_list"))
        create_2 = self.client.post(
            reverse("accounts:address_create"),
            data={
                "recipient_name": "Alice Studio",
                "address_line_1": "22 Baner Road",
                "address_line_2": "",
                "landmark": "",
                "city": "Pune",
                "state": "Maharashtra",
                "postal_code": "411045",
                "is_default": "on",
            },
        )
        self.assertRedirects(create_2, reverse("accounts:address_list"))

        alice_addresses = list(CustomerAddress.objects.filter(customer=alice_profile))
        self.assertEqual(len(alice_addresses), 2)
        self.assertEqual(alice_addresses[0].recipient_name, "Alice Studio")
        self.assertTrue(alice_addresses[0].is_default)

        # List page shows Alice's addresses and NEVER Bob's
        list_resp = self.client.get(reverse("accounts:address_list"))
        self.assertContains(list_resp, "Alice Studio")
        self.assertNotContains(list_resp, "Bob Private")

        # IDOR protection: Alice cannot edit, set-default, or delete Bob's address
        self.assertEqual(
            self.client.get(reverse("accounts:address_edit", args=[bob_addr.pk])).status_code,
            404,
        )
        self.assertEqual(
            self.client.post(
                reverse("accounts:address_set_default", args=[bob_addr.pk])
            ).status_code,
            404,
        )
        self.assertEqual(
            self.client.post(reverse("accounts:address_delete", args=[bob_addr.pk])).status_code,
            404,
        )
        self.assertTrue(CustomerAddress.objects.filter(pk=bob_addr.pk).exists())

        # Alice can delete her own address
        del_resp = self.client.post(
            reverse("accounts:address_delete", args=[alice_addresses[0].pk])
        )
        self.assertRedirects(del_resp, reverse("accounts:address_list"))
        self.assertEqual(CustomerAddress.objects.filter(customer=alice_profile).count(), 1)
