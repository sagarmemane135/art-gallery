from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import CustomerAddress, CustomerProfile, User
from apps.accounts.services import save_customer_address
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
from apps.store_settings.models import TaxInvoiceSettings, TaxInvoiceSettingsAuditLog


class M10TaxAndInvoiceTests(TestCase):
    def setUp(self) -> None:
        self.creator = User.objects.create_superuser(
            email="creator@example.com",
            password="CreatorPass!2026",
        )
        self.alice = User.objects.create_user(
            email="alice@example.com",
            password="GalleryPass!2026",
            email_verified=True,
        )
        self.alice_profile = CustomerProfile.objects.create(user=self.alice, display_name="Alice")
        self.alice_addr = save_customer_address(
            profile=self.alice_profile,
            address=CustomerAddress(
                recipient_name="Alice",
                address_line_1="14 Prabhat Road",
                city="Pune",
                state="Maharashtra",
                postal_code="411004",
            ),
        )
        self.bob = User.objects.create_user(
            email="bob@example.com",
            password="GalleryPass!2026",
            email_verified=True,
        )
        self.bob_profile = CustomerProfile.objects.create(user=self.bob, display_name="Bob")

        self.cat = Category.objects.create(name="Paintings")
        self.artwork = Product.objects.create(
            category=self.cat,
            name="Misty Hills",
            description="Acrylic.",
            base_price=Decimal("2000.00"),
            publication_status=Product.PublicationStatus.PUBLISHED,
        )
        adjust_stock(product=self.artwork, new_available_quantity=5, reason="Opening stock")

    def _complete_order_to_verified(self):
        add_to_order_prep(profile=self.alice_profile, product=self.artwork, quantity=1)
        order = submit_order_request(profile=self.alice_profile, address=self.alice_addr)
        quote = issue_order_quote(
            order=order,
            shipping_amount=Decimal("200.00"),
            actor=self.creator,
        )
        approve_order_quote(profile=self.alice_profile, order=order, quote_id=quote.pk)
        order.refresh_from_db()
        sub = submit_payment_reference(
            profile=self.alice_profile,
            order=order,
            method=PaymentInstruction.Method.UPI,
            transaction_reference="UPI-TAX-TEST-01",
        )
        verify_payment_submission(
            submission=sub,
            outcome=PaymentVerification.Outcome.VERIFIED,
            verifier=self.creator,
        )
        order.refresh_from_db()
        return order

    def test_default_non_gst_mode_applies_zero_tax_and_renders_order_receipt(self) -> None:
        cfg = TaxInvoiceSettings.get_solo()
        self.assertFalse(cfg.gst_enabled)
        self.assertEqual(cfg.tax_rate_percent, Decimal("0.00"))

        order = self._complete_order_to_verified()
        self.assertEqual(order.tax_amount, Decimal("0.00"))
        self.assertEqual(order.grand_total, Decimal("2200.00"))
        self.assertTrue(order.invoice_number.startswith("INV-"))

        self.client.force_login(self.alice)
        resp = self.client.get(reverse("orders:order_invoice", args=[order.order_reference]))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Order Receipt")
        self.assertNotContains(resp, "GSTIN")
        self.assertNotContains(resp, "Tax Invoice")

        # IDOR: Bob gets 404 on Alice's receipt
        self.client.force_login(self.bob)
        self.assertEqual(
            self.client.get(reverse("orders:order_invoice", args=[order.order_reference])).status_code,
            404,
        )

    def test_admin_can_configure_gst_audited_and_historical_orders_stay_unchanged(self) -> None:
        # First order under default non-GST
        non_gst_order = self._complete_order_to_verified()

        # Non-staff cannot access TaxInvoiceSettings admin
        self.client.force_login(self.alice)
        self.assertEqual(
            self.client.get(reverse("admin:store_settings_taxinvoicesettings_changelist")).status_code,
            302,
        )

        # Creator enables GST (12%) via Unfold admin -> audit log recorded
        cfg = TaxInvoiceSettings.get_solo()
        self.client.force_login(self.creator)
        edit_resp = self.client.post(
            reverse("admin:store_settings_taxinvoicesettings_change", args=[cfg.pk]),
            data={
                "business_legal_name": "Studio Green Art LLP",
                "business_address": "Pune, Maharashtra",
                "gst_enabled": "on",
                "gstin": "27ABCDE1234F1Z5",
                "tax_label": "GST",
                "tax_rate_percent": "12.00",
                "document_title_non_gst": "Order Receipt",
                "document_title_gst": "Tax Invoice",
                "invoice_prefix": "GST-",
                "footer_note": "Thank you for supporting independent art.",
            },
        )
        self.assertEqual(edit_resp.status_code, 302)
        self.assertEqual(TaxInvoiceSettingsAuditLog.objects.count(), 1)
        self.assertEqual(TaxInvoiceSettingsAuditLog.objects.first().changed_by, self.creator)

        # New order gets 12% GST on (2000 + 200 = 2200) -> 264.00 -> total 2464.00
        gst_order = self._complete_order_to_verified()
        self.assertEqual(gst_order.tax_amount, Decimal("264.00"))
        self.assertEqual(gst_order.grand_total, Decimal("2464.00"))
        self.assertTrue(gst_order.invoice_number.startswith("GST-"))

        self.client.force_login(self.alice)
        gst_resp = self.client.get(reverse("orders:order_invoice", args=[gst_order.order_reference]))
        self.assertEqual(gst_resp.status_code, 200)
        self.assertContains(gst_resp, "Tax Invoice")
        self.assertContains(gst_resp, "27ABCDE1234F1Z5")
        self.assertContains(gst_resp, "264.00")

        # Historical non-GST order remains untouched as Order Receipt with zero tax
        non_gst_order.refresh_from_db()
        self.assertEqual(non_gst_order.tax_amount, Decimal("0.00"))
        old_resp = self.client.get(
            reverse("orders:order_invoice", args=[non_gst_order.order_reference])
        )
        self.assertContains(old_resp, "Order Receipt")
        self.assertNotContains(old_resp, "Tax Invoice")
