from django.core.exceptions import ValidationError
from django.test import TestCase, override_settings

from apps.accounts.models import CustomerAddress, CustomerProfile, User
from apps.accounts.services import (
    delete_customer_address,
    save_customer_address,
    set_default_address,
)
from apps.accounts.validators import (
    is_disposable_email,
    normalize_email,
    validate_indian_postal_code,
    validate_non_disposable_email,
    validate_optional_phone,
)


class AccountsValidatorUnitTests(TestCase):
    def test_normalize_email_strips_and_lowercases(self) -> None:
        self.assertEqual(normalize_email("  Alice.Art@Example.COM  "), "alice.art@example.com")

    def test_disposable_email_domain_and_subdomain_blocked(self) -> None:
        self.assertTrue(is_disposable_email("temp@mailinator.com"))
        self.assertTrue(is_disposable_email("user@sub.yopmail.com"))
        with self.assertRaises(ValidationError):
            validate_non_disposable_email("throwaway@10minutemail.com")

    def test_normal_email_allowed(self) -> None:
        self.assertFalse(is_disposable_email("collector@gmail.com"))
        validate_non_disposable_email("collector@gmail.com")

    @override_settings(DISPOSABLE_EMAIL_EXTRA_DOMAINS=["custom-burner.example"])
    def test_extra_disposable_domain_from_settings_blocked(self) -> None:
        self.assertTrue(is_disposable_email("foo@custom-burner.example"))

    def test_indian_postal_code_validation(self) -> None:
        validate_indian_postal_code("411001")
        with self.assertRaises(ValidationError):
            validate_indian_postal_code("011001")
        with self.assertRaises(ValidationError):
            validate_indian_postal_code("41100")
        with self.assertRaises(ValidationError):
            validate_indian_postal_code("41100A")

    def test_optional_phone_validation(self) -> None:
        validate_optional_phone("")
        validate_optional_phone("+91 98765-43210")
        validate_optional_phone("9876543210")
        with self.assertRaises(ValidationError):
            validate_optional_phone("12345")
        with self.assertRaises(ValidationError):
            validate_optional_phone("not-a-phone")


class AddressServiceUnitTests(TestCase):
    def setUp(self) -> None:
        self.user = User.objects.create_user(
            email="buyer@example.com",
            password="StrongPassword!123",
            email_verified=True,
        )
        self.profile = CustomerProfile.objects.create(user=self.user, display_name="Buyer One")

    def _make_address(self, recipient: str, is_default: bool = False) -> CustomerAddress:
        return CustomerAddress(
            recipient_name=recipient,
            address_line_1="12 MG Road",
            city="Pune",
            state="Maharashtra",
            postal_code="411001",
            is_default=is_default,
        )

    def test_first_address_becomes_default_automatically(self) -> None:
        addr = save_customer_address(profile=self.profile, address=self._make_address("Home"))
        self.assertTrue(addr.is_default)

    def test_only_one_default_address_per_customer(self) -> None:
        a1 = save_customer_address(profile=self.profile, address=self._make_address("Home"))
        a2 = save_customer_address(
            profile=self.profile,
            address=self._make_address("Studio", is_default=True),
        )
        a1.refresh_from_db()
        self.assertFalse(a1.is_default)
        self.assertTrue(a2.is_default)

        set_default_address(profile=self.profile, address_id=a1.pk)
        a1.refresh_from_db()
        a2.refresh_from_db()
        self.assertTrue(a1.is_default)
        self.assertFalse(a2.is_default)

    def test_deleting_default_address_promotes_remaining_address(self) -> None:
        a1 = save_customer_address(profile=self.profile, address=self._make_address("Home"))
        a2 = save_customer_address(profile=self.profile, address=self._make_address("Office"))
        delete_customer_address(profile=self.profile, address_id=a1.pk)
        a2.refresh_from_db()
        self.assertTrue(a2.is_default)
