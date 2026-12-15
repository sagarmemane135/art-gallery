from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import CustomerAddress, CustomerProfile, User
from apps.accounts.services import save_customer_address
from apps.analytics.services import build_creator_analytics
from apps.catalog.models import Category, Product
from apps.inventory.services import adjust_stock
from apps.orders.services import (
    add_to_order_prep,
    approve_order_quote,
    issue_order_quote,
    submit_order_request,
)
from apps.payments.models import PaymentInstruction, PaymentVerification
from apps.payments.services import submit_payment_reference, verify_payment_submission
from apps.store_settings.models import StoreProfileSettings


class M11SettingsAndAnalyticsTests(TestCase):
    def setUp(self) -> None:
        self.creator = User.objects.create_superuser(
            email="creator@example.com",
            password="CreatorPass!2026",
        )
        self.alice = User.objects.create_user(
            email="alice.private@example.com",
            password="GalleryPass!2026",
            email_verified=True,
        )
        self.alice_profile = CustomerProfile.objects.create(user=self.alice, display_name="Alice")
        self.alice_addr = save_customer_address(
            profile=self.alice_profile,
            address=CustomerAddress(
                recipient_name="Alice Secret",
                address_line_1="14 Prabhat Road",
                city="Pune",
                state="Maharashtra",
                postal_code="411004",
            ),
        )
        self.cat = Category.objects.create(name="Paintings")
        self.art1 = Product.objects.create(
            category=self.cat,
            name="Forest Canopy",
            description="Acrylic.",
            base_price=Decimal("3000.00"),
            publication_status=Product.PublicationStatus.PUBLISHED,
        )
        adjust_stock(product=self.art1, new_available_quantity=3, reason="Opening")

        self.art2 = Product.objects.create(
            category=self.cat,
            name="Sold Out Sketch",
            description="Ink.",
            base_price=Decimal("1000.00"),
            publication_status=Product.PublicationStatus.PUBLISHED,
        )
        adjust_stock(product=self.art2, new_available_quantity=0, reason="Sold out")

    def test_store_profile_settings_and_whatsapp_support_link_rendered(self) -> None:
        profile = StoreProfileSettings.get_solo()
        profile.store_name = "Verdant Studio"
        profile.hero_heading = "Curated Indian Artworks"
        profile.whatsapp_number = "+91 98765 43210"
        profile.save()

        home_resp = self.client.get(reverse("core:home"))
        self.assertEqual(home_resp.status_code, 200)
        self.assertContains(home_resp, "Verdant Studio")
        self.assertContains(home_resp, "Curated Indian Artworks")
        self.assertContains(home_resp, "https://wa.me/919876543210")

    def test_analytics_counts_only_verified_revenue_blocks_non_staff_and_hides_pii(self) -> None:
        # Order 1: Verified payment -> counted in verified revenue (3000 + 200 = 3200)
        add_to_order_prep(profile=self.alice_profile, product=self.art1, quantity=1)
        o1 = submit_order_request(profile=self.alice_profile, address=self.alice_addr)
        q1 = issue_order_quote(order=o1, shipping_amount=Decimal("200.00"), actor=self.creator)
        approve_order_quote(profile=self.alice_profile, order=o1, quote_id=q1.pk)
        o1.refresh_from_db()
        s1 = submit_payment_reference(
            profile=self.alice_profile,
            order=o1,
            method=PaymentInstruction.Method.UPI,
            transaction_reference="UPI-REV-01",
        )
        verify_payment_submission(
            submission=s1,
            outcome=PaymentVerification.Outcome.VERIFIED,
            verifier=self.creator,
        )

        # Order 2: Submitted only (unverified) -> NOT counted in verified revenue
        add_to_order_prep(profile=self.alice_profile, product=self.art1, quantity=1)
        submit_order_request(profile=self.alice_profile, address=self.alice_addr)

        metrics = build_creator_analytics(period="30d")
        self.assertEqual(metrics["total_orders"], 2)
        self.assertEqual(metrics["verified_order_count"], 1)
        self.assertEqual(metrics["verified_revenue"], Decimal("3200.00"))
        self.assertEqual(metrics["pending_actions"]["orders_awaiting_quote"], 1)
        self.assertEqual(len(metrics["low_stock_items"]), 1)  # art1 has 2 left
        self.assertEqual(len(metrics["out_of_stock_items"]), 1)  # art2 has 0 left

        # Non-staff customer blocked from /admin/analytics/
        self.client.force_login(self.alice)
        self.assertEqual(self.client.get(reverse("analytics:dashboard")).status_code, 302)

        # Staff creator sees dashboard without any customer PII
        self.client.force_login(self.creator)
        dash_resp = self.client.get(reverse("analytics:dashboard"))
        self.assertEqual(dash_resp.status_code, 200)
        self.assertContains(dash_resp, "3200.00")
        self.assertContains(dash_resp, "Forest Canopy")
        self.assertNotContains(dash_resp, "alice.private@example.com")
        self.assertNotContains(dash_resp, "14 Prabhat Road")
