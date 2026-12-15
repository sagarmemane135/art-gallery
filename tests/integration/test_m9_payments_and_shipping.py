import tempfile
from decimal import Decimal

from django.core.exceptions import PermissionDenied, ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.accounts.models import CustomerAddress, CustomerProfile, User
from apps.accounts.services import save_customer_address
from apps.catalog.models import Category, Product
from apps.inventory.models import InventoryItem
from apps.inventory.services import adjust_stock
from apps.orders.models import Order, ShipmentRecord
from apps.orders.services import (
    add_to_order_prep,
    approve_order_quote,
    issue_order_quote,
    submit_order_request,
    transition_order_fulfilment_status,
)
from apps.payments.models import (
    PaymentInstruction,
    PaymentSubmission,
    PaymentVerification,
)
from apps.payments.services import verify_payment_submission
from tests.unit.test_media_and_inventory import make_test_image_bytes


class M9PaymentsAndShippingTests(TestCase):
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
                address_line_1="10 FC Road",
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

        self.category = Category.objects.create(name="Paintings")
        self.artwork = Product.objects.create(
            category=self.category,
            name="Coastal Rain",
            description="Original watercolour.",
            base_price=Decimal("3000.00"),
            publication_status=Product.PublicationStatus.PUBLISHED,
        )
        adjust_stock(product=self.artwork, new_available_quantity=3, reason="Opening stock")

        self.upi_instr = PaymentInstruction.objects.create(
            method=PaymentInstruction.Method.UPI,
            display_name="Studio UPI",
            upi_id="studio@upi",
            payee_name="Art Gallery Studio",
            is_active=True,
        )
        self.inactive_instr = PaymentInstruction.objects.create(
            method=PaymentInstruction.Method.BANK_TRANSFER,
            display_name="Old Closed Bank",
            bank_account_number="0000000000",
            is_active=False,
        )

    def _create_quoted_order(self) -> tuple[Order, object]:
        add_to_order_prep(profile=self.alice_profile, product=self.artwork, quantity=1)
        order = submit_order_request(profile=self.alice_profile, address=self.alice_addr)
        quote = issue_order_quote(
            order=order,
            shipping_amount=Decimal("250.00"),
            actor=self.creator,
        )
        return order, quote

    def test_payment_hidden_before_quote_approval_and_cannot_ship_unverified(self) -> None:
        order, _ = self._create_quoted_order()
        self.client.force_login(self.alice)

        # Payment instructions must NOT appear before quote approval (FR-072)
        detail = self.client.get(reverse("orders:order_detail", args=[order.order_reference]))
        self.assertNotContains(detail, "studio@upi")
        self.assertNotContains(detail, "Submit Payment Reference")

        # Direct POST to submit payment before quote approval is rejected
        resp = self.client.post(
            reverse("payments:submit", args=[order.order_reference]),
            data={
                "method": PaymentInstruction.Method.UPI,
                "transaction_reference": "UTR123456789",
            },
        )
        self.assertRedirects(resp, reverse("orders:order_detail", args=[order.order_reference]))
        self.assertEqual(PaymentSubmission.objects.count(), 0)

        # Cannot ship before payment is verified
        with self.assertRaises(ValidationError):
            transition_order_fulfilment_status(
                order=order,
                new_status=Order.Status.SHIPPED,
                actor=self.creator,
            )

    def test_full_payment_submission_rejection_manual_verification_stock_deduction_and_shipping(self) -> None:
        order, quote = self._create_quoted_order()
        approve_order_quote(profile=self.alice_profile, order=order, quote_id=quote.pk)
        order.refresh_from_db()
        self.assertEqual(order.status, Order.Status.AWAITING_PAYMENT)

        self.client.force_login(self.alice)
        detail = self.client.get(reverse("orders:order_detail", args=[order.order_reference]))
        self.assertContains(detail, "studio@upi")
        self.assertContains(detail, "upi://pay?")
        self.assertNotContains(detail, "Old Closed Bank")

        with tempfile.TemporaryDirectory() as tmpdir:
            with override_settings(MEDIA_ROOT=tmpdir):
                evidence = SimpleUploadedFile(
                    "upi_receipt.jpg",
                    make_test_image_bytes("JPEG", with_exif=True),
                    content_type="image/jpeg",
                )
                sub_resp = self.client.post(
                    reverse("payments:submit", args=[order.order_reference]),
                    data={
                        "method": PaymentInstruction.Method.UPI,
                        "transaction_reference": "UPI-WRONG-001",
                        "evidence_image": evidence,
                    },
                )
                self.assertRedirects(
                    sub_resp, reverse("orders:order_detail", args=[order.order_reference])
                )
                order.refresh_from_db()
                sub1 = PaymentSubmission.objects.get(order=order)
                # Screenshot + reference NEVER marks order paid (FR-074)
                self.assertEqual(order.status, Order.Status.PAYMENT_UNDER_REVIEW)
                self.assertEqual(sub1.status, PaymentSubmission.Status.PENDING)

                # Customer cannot verify their own payment
                with self.assertRaises(PermissionDenied):
                    verify_payment_submission(
                        submission=sub1,
                        outcome=PaymentVerification.Outcome.VERIFIED,
                        verifier=self.alice,
                    )

                # IDOR: Bob cannot view Alice's evidence image
                self.client.force_login(self.bob)
                self.assertEqual(
                    self.client.get(reverse("payments:evidence", args=[sub1.pk])).status_code,
                    404,
                )

                # Creator rejects sub1 -> order returns to awaiting_payment
                verify_payment_submission(
                    submission=sub1,
                    outcome=PaymentVerification.Outcome.REJECTED,
                    internal_note="SECRET_INTERNAL_MISMATCH_NOTE",
                    verifier=self.creator,
                )
                order.refresh_from_db()
                self.assertEqual(order.status, Order.Status.AWAITING_PAYMENT)

                # Alice submits corrected reference sub2
                self.client.force_login(self.alice)
                self.client.post(
                    reverse("payments:submit", args=[order.order_reference]),
                    data={
                        "method": PaymentInstruction.Method.UPI,
                        "transaction_reference": "UPI-VALID-999",
                    },
                )
                sub2 = PaymentSubmission.objects.get(transaction_reference="UPI-VALID-999")

                # Creator verifies sub2 via Unfold admin view -> permanently deducts reserved stock (D-030)
                self.client.force_login(self.creator)
                verify_url = reverse("admin:payments_paymentsubmission_verify", args=[sub2.pk])
                v_resp = self.client.post(
                    verify_url,
                    data={
                        "outcome": PaymentVerification.Outcome.VERIFIED,
                        "internal_note": "CONFIDENTIAL_BANK_STATEMENT_MATCH_42",
                    },
                )
                self.assertEqual(v_resp.status_code, 302)

                order.refresh_from_db()
                inv = InventoryItem.objects.get(product=self.artwork)
                self.assertEqual(order.status, Order.Status.PAYMENT_VERIFIED)
                self.assertFalse(order.stock_reserved)
                # Started with 3 on-hand, 1 reserved -> now 2 on-hand, 0 reserved!
                self.assertEqual(inv.available_quantity, 2)
                self.assertEqual(inv.reserved_quantity, 0)
                self.assertEqual(inv.sellable_quantity, 2)

                # Fulfilment transitions + shipment tracking
                ShipmentRecord.objects.create(
                    order=order,
                    carrier_name="India Post Speed Post",
                    tracking_number="EM123456789IN",
                    updated_by=self.creator,
                )
                transition_order_fulfilment_status(
                    order=order, new_status=Order.Status.PROCESSING, actor=self.creator
                )
                transition_order_fulfilment_status(
                    order=order, new_status=Order.Status.SHIPPED, actor=self.creator
                )
                transition_order_fulfilment_status(
                    order=order, new_status=Order.Status.DELIVERED, actor=self.creator
                )

                # Customer sees tracking details and NEVER sees internal verification notes
                self.client.force_login(self.alice)
                final_detail = self.client.get(
                    reverse("orders:order_detail", args=[order.order_reference])
                )
                self.assertContains(final_detail, "India Post Speed Post")
                self.assertContains(final_detail, "EM123456789IN")
                self.assertNotContains(final_detail, "SECRET_INTERNAL_MISMATCH_NOTE")
                self.assertNotContains(final_detail, "CONFIDENTIAL_BANK_STATEMENT_MATCH_42")
