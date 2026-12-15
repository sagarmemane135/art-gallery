"""Milestone M13: End-to-End SRS Section 8 Happy Path & Phase 1 Security Boundary Tests."""
import json
import re
import tempfile
from decimal import Decimal

from django.core import mail
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from apps.accounts.models import CustomerAddress, User
from apps.catalog.media_utils import validate_and_sanitize_image
from apps.catalog.models import Category, Product, ProductImage, ProductOption
from apps.inventory.models import InventoryItem
from apps.inventory.services import adjust_stock
from apps.orders.models import CustomisationRequest, Order, OrderQuote, ShipmentRecord
from apps.orders.services import transition_order_fulfilment_status
from apps.payments.models import PaymentInstruction, PaymentSubmission, PaymentVerification
from apps.store_settings.models import StoreProfileSettings
from apps.wishlist.models import WishlistItem
from tests.unit.test_media_and_inventory import make_test_image_bytes


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class M13EndToEndAcceptanceTests(TestCase):
    def setUp(self) -> None:
        cache.clear()
        self.creator = User.objects.create_superuser(
            email="creator@example.com",
            password="CreatorPass!2026",
        )
        cfg = StoreProfileSettings.get_solo()
        cfg.store_name = "Verdant Art Gallery"
        cfg.whatsapp_number = "919876500000"
        cfg.save()

        PaymentInstruction.objects.create(
            method=PaymentInstruction.Method.UPI,
            display_name="Studio UPI",
            upi_id="verdant@upi",
            payee_name="Verdant Art Gallery",
            is_active=True,
        )

        self.category = Category.objects.create(name="Original Paintings")
        self.artwork = Product.objects.create(
            category=self.category,
            name="Monsoon Banyan",
            description="Original acrylic painting on cotton canvas.",
            base_price=Decimal("4500.00"),
            publication_status=Product.PublicationStatus.PUBLISHED,
            is_customisable=True,
        )
        self.frame_option = ProductOption.objects.create(
            product=self.artwork,
            label="Frame",
            value="Natural Teak Frame",
            price_adjustment=Decimal("850.00"),
        )
        adjust_stock(product=self.artwork, new_available_quantity=2, reason="Opening studio stock")

    def test_srs_section_8_full_end_to_end_happy_path(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            with override_settings(MEDIA_ROOT=tmpdir):
                ProductImage.objects.create(
                    product=self.artwork,
                    image=validate_and_sanitize_image(
                        SimpleUploadedFile("banyan.jpg", make_test_image_bytes("JPEG"))
                    ),
                    alt_text="Monsoon Banyan painting",
                )

                # 1. Guest browses published product & checks local wishlist endpoint
                self.assertEqual(self.client.get(reverse("core:home")).status_code, 200)
                detail_url = reverse("catalog:product_detail", args=[self.artwork.slug])
                guest_detail = self.client.get(detail_url)
                self.assertEqual(guest_detail.status_code, 200)
                self.assertContains(guest_detail, "Sign in to prepare order request")

                guest_wl = self.client.get(
                    reverse("wishlist:guest_items"), data={"ids": str(self.artwork.pk)}
                )
                self.assertContains(guest_wl, "Monsoon Banyan")

                # 2. Guest blocked from preparing order directly
                self.assertEqual(self.client.get(reverse("orders:prep_list")).status_code, 302)

                # 3. Guest registers, verifies email, and signs in
                password = "CollectorPass!2026"
                reg_resp = self.client.post(
                    reverse("accounts:register"),
                    data={
                        "email": "collector@example.com",
                        "display_name": "Meera Kulkarni",
                        "phone_number": "+91 9822011223",
                        "whatsapp_number": "+91 9822011223",
                        "password1": password,
                        "password2": password,
                    },
                )
                self.assertRedirects(reg_resp, reverse("accounts:verification_sent"))
                match = re.search(r"(/accounts/verify-email/[^\s]+)", mail.outbox[-1].body)
                self.assertIsNotNone(match)
                self.client.get(match.group(1))

                login_resp = self.client.post(
                    reverse("accounts:login"),
                    data={"email": "collector@example.com", "password": password},
                )
                self.assertRedirects(login_resp, reverse("accounts:profile"))

                # Merge guest wishlist into account
                merge_resp = self.client.post(
                    reverse("wishlist:merge"),
                    data=json.dumps({"product_ids": [self.artwork.pk]}),
                    content_type="application/json",
                )
                self.assertEqual(merge_resp.json(), {"merged": 1})
                self.assertEqual(WishlistItem.objects.count(), 1)

                # 4. Customer saves India delivery address, prepares order, submits customisation & order request
                self.client.post(
                    reverse("accounts:address_create"),
                    data={
                        "recipient_name": "Meera Kulkarni",
                        "address_line_1": "42 Bhandarkar Road",
                        "address_line_2": "",
                        "landmark": "",
                        "city": "Pune",
                        "state": "Maharashtra",
                        "postal_code": "411004",
                        "is_default": "on",
                    },
                )
                addr = CustomerAddress.objects.get(recipient_name="Meera Kulkarni")

                cust_img = SimpleUploadedFile(
                    "room_ref.jpg",
                    make_test_image_bytes("JPEG", with_exif=True),
                    content_type="image/jpeg",
                )
                self.client.post(
                    reverse("orders:customisation_create", args=[self.artwork.slug]),
                    data={
                        "option": str(self.frame_option.pk),
                        "description": "Please include a brass hanging hook on the back.",
                        "reference_image": cust_img,
                    },
                )
                cust_req = CustomisationRequest.objects.get()

                self.client.post(
                    reverse("orders:prep_add"),
                    data={
                        "product_id": str(self.artwork.pk),
                        "option_id": str(self.frame_option.pk),
                        "quantity": "1",
                    },
                )
                # Browser tampering with totals is ignored (server computes from DB)
                self.client.post(
                    reverse("orders:order_submit"),
                    data={
                        "address": str(addr.pk),
                        "customisations": [str(cust_req.pk)],
                        "customer_note": "Weekend delivery preferred.",
                        "grand_total": "1.00",
                    },
                )
                order = Order.objects.get()
                self.assertEqual(order.items_subtotal_snapshot, Decimal("5350.00"))
                self.assertEqual(order.status, Order.Status.SUBMITTED_PENDING_REVIEW)

                # 5. Creator issues final quote including shipping -> reserves 1 copy
                creator_client = Client()
                creator_client.force_login(self.creator)
                creator_client.post(
                    reverse("admin:orders_order_issue_quote", args=[order.pk]),
                    data={
                        "shipping_amount": "350.00",
                        "extra_charges_amount": "100.00",
                        "validity_hours": "72",
                        "notes": "Includes brass hook and protective crate.",
                    },
                )
                order.refresh_from_db()
                quote = OrderQuote.objects.get(order=order, version=1)
                self.assertEqual(quote.total, Decimal("5800.00"))
                self.assertEqual(InventoryItem.objects.get(product=self.artwork).reserved_quantity, 1)

                # 6. Customer approves final quote -> payment instructions appear
                self.client.post(
                    reverse("orders:quote_approve", args=[order.order_reference, quote.pk])
                )
                detail_after_approve = self.client.get(
                    reverse("orders:order_detail", args=[order.order_reference])
                )
                self.assertContains(detail_after_approve, "verdant@upi")
                self.assertContains(detail_after_approve, "upi://pay?")

                # 7. Customer submits payment reference + screenshot (remains pending)
                pay_img = SimpleUploadedFile(
                    "upi_proof.png", make_test_image_bytes("PNG"), content_type="image/png"
                )
                self.client.post(
                    reverse("payments:submit", args=[order.order_reference]),
                    data={
                        "method": PaymentInstruction.Method.UPI,
                        "transaction_reference": "UTR-E2E-778899",
                        "evidence_image": pay_img,
                    },
                )
                order.refresh_from_db()
                sub = PaymentSubmission.objects.get(order=order)
                self.assertEqual(order.status, Order.Status.PAYMENT_UNDER_REVIEW)

                # 8. Creator manually verifies payment -> stock permanently deducted, receipt generated
                creator_client.post(
                    reverse("admin:payments_paymentsubmission_verify", args=[sub.pk]),
                    data={
                        "outcome": PaymentVerification.Outcome.VERIFIED,
                        "internal_note": "PRIVATE_RECON_ID_8899",
                    },
                )
                order.refresh_from_db()
                inv = InventoryItem.objects.get(product=self.artwork)
                self.assertEqual(order.status, Order.Status.PAYMENT_VERIFIED)
                self.assertEqual(inv.available_quantity, 1)
                self.assertEqual(inv.reserved_quantity, 0)
                self.assertTrue(order.invoice_number.startswith("INV-"))

                # 9. Creator records shipment and marks shipped -> customer sees tracking, receipt & WhatsApp support
                ShipmentRecord.objects.create(
                    order=order,
                    carrier_name="DTDC",
                    tracking_number="DTDC445566",
                    updated_by=self.creator,
                )
                transition_order_fulfilment_status(
                    order=order, new_status=Order.Status.SHIPPED, actor=self.creator
                )

                final_page = self.client.get(
                    reverse("orders:order_detail", args=[order.order_reference])
                )
                self.assertContains(final_page, "DTDC445566")
                self.assertContains(final_page, "https://wa.me/919876500000")
                self.assertNotContains(final_page, "PRIVATE_RECON_ID_8899")

                receipt_page = self.client.get(
                    reverse("orders:order_invoice", args=[order.order_reference])
                )
                self.assertEqual(receipt_page.status_code, 200)
                self.assertContains(receipt_page, "Order Receipt")
                self.assertContains(receipt_page, "5800.00")


class M13SecurityAndScopeBoundaryTests(TestCase):
    def test_phase_1_exclusions_not_exposed(self) -> None:
        """Verify multi-seller marketplace and self-service refund/return routes are not exposed (FR-084, FR-111)."""
        for forbidden_path in (
            "/sellers/",
            "/seller/dashboard/",
            "/marketplace/",
            "/refunds/",
            "/returns/",
        ):
            self.assertEqual(self.client.get(forbidden_path).status_code, 404)

    def test_csrf_enforced_on_state_changing_post(self) -> None:
        csrf_client = Client(enforce_csrf_checks=True)
        resp = csrf_client.post(
            reverse("accounts:login"),
            data={"email": "nobody@example.com", "password": "wrong"},
        )
        self.assertEqual(resp.status_code, 403)
