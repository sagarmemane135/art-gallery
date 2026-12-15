from decimal import Decimal
from unittest import mock

from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.accounts.models import CustomerAddress, CustomerProfile, User
from apps.accounts.services import save_customer_address
from apps.catalog.models import Category, Product
from apps.inventory.services import adjust_stock
from apps.notifications.models import NotificationLog
from apps.orders.models import Order, ShipmentRecord
from apps.orders.services import (
    add_to_order_prep,
    approve_order_quote,
    issue_order_quote,
    submit_order_request,
    transition_order_fulfilment_status,
)
from apps.payments.models import PaymentInstruction, PaymentVerification
from apps.payments.services import submit_payment_reference, verify_payment_submission
from apps.store_settings.models import StoreProfileSettings


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class M12NotificationsAndWhatsAppTests(TestCase):
    def setUp(self) -> None:
        self.creator = User.objects.create_superuser(
            email="creator@example.com",
            password="CreatorPass!2026",
        )
        self.alice = User.objects.create_user(
            email="alice.collector@example.com",
            password="GalleryPass!2026",
            email_verified=True,
        )
        self.alice_profile = CustomerProfile.objects.create(
            user=self.alice,
            display_name="Alice",
            whatsapp_number="+91 9876543210",
        )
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
        self.cat = Category.objects.create(name="Paintings")
        self.art = Product.objects.create(
            category=self.cat,
            name="Green Meadow",
            description="Acrylic.",
            base_price=Decimal("2500.00"),
            publication_status=Product.PublicationStatus.PUBLISHED,
        )
        adjust_stock(product=self.art, new_available_quantity=4, reason="Opening")

        cfg = StoreProfileSettings.get_solo()
        cfg.whatsapp_number = "919999888877"
        cfg.save()

    def test_order_lifecycle_sends_emails_logs_masked_recipients_and_hides_internal_notes(self) -> None:
        mail.outbox.clear()
        add_to_order_prep(profile=self.alice_profile, product=self.art, quantity=1)
        order = submit_order_request(profile=self.alice_profile, address=self.alice_addr)
        quote = issue_order_quote(order=order, shipping_amount=Decimal("200.00"), actor=self.creator)
        approve_order_quote(profile=self.alice_profile, order=order, quote_id=quote.pk)
        order.refresh_from_db()

        sub1 = submit_payment_reference(
            profile=self.alice_profile,
            order=order,
            method=PaymentInstruction.Method.UPI,
            transaction_reference="BAD-REF-01",
        )
        verify_payment_submission(
            submission=sub1,
            outcome=PaymentVerification.Outcome.REJECTED,
            internal_note="TOP_SECRET_BANK_NOTE_1",
            verifier=self.creator,
        )

        sub2 = submit_payment_reference(
            profile=self.alice_profile,
            order=order,
            method=PaymentInstruction.Method.UPI,
            transaction_reference="GOOD-REF-02",
        )
        verify_payment_submission(
            submission=sub2,
            outcome=PaymentVerification.Outcome.VERIFIED,
            internal_note="TOP_SECRET_BANK_NOTE_2",
            verifier=self.creator,
        )
        ShipmentRecord.objects.create(
            order=order,
            carrier_name="BlueDart",
            tracking_number="BD998877",
            updated_by=self.creator,
        )
        transition_order_fulfilment_status(
            order=order, new_status=Order.Status.SHIPPED, actor=self.creator
        )

        # 5 lifecycle emails sent: submitted, quote_issued, payment_rejected, payment_verified, shipped
        self.assertEqual(len(mail.outbox), 5)
        all_bodies = "\n".join(m.body for m in mail.outbox)
        self.assertIn(order.order_reference, all_bodies)
        self.assertIn("BlueDart", all_bodies)
        self.assertIn("BD998877", all_bodies)
        self.assertNotIn("TOP_SECRET_BANK_NOTE_1", all_bodies)
        self.assertNotIn("TOP_SECRET_BANK_NOTE_2", all_bodies)

        logs = list(NotificationLog.objects.filter(order_reference=order.order_reference))
        self.assertEqual(len(logs), 5)
        for log in logs:
            self.assertEqual(log.status, NotificationLog.Status.SENT)
            self.assertEqual(log.recipient_masked, "al***@example.com")

        # Order detail renders order-specific pre-filled WhatsApp support link
        self.client.force_login(self.alice)
        detail = self.client.get(reverse("orders:order_detail", args=[order.order_reference]))
        self.assertContains(detail, "https://wa.me/919999888877")
        self.assertContains(detail, order.order_reference)

    def test_email_delivery_failure_never_corrupts_order_or_payment_state(self) -> None:
        add_to_order_prep(profile=self.alice_profile, product=self.art, quantity=1)
        with mock.patch("apps.notifications.adapters.send_mail", side_effect=RuntimeError("SMTP down")):
            order = submit_order_request(profile=self.alice_profile, address=self.alice_addr)
            quote = issue_order_quote(order=order, shipping_amount=Decimal("150.00"), actor=self.creator)

        order.refresh_from_db()
        self.assertEqual(order.status, Order.Status.AWAITING_CUSTOMER_QUOTE_DECISION)
        self.assertEqual(quote.total, Decimal("2650.00"))

        failed_logs = NotificationLog.objects.filter(
            order_reference=order.order_reference,
            status=NotificationLog.Status.FAILED,
        )
        self.assertEqual(failed_logs.count(), 2)
        self.assertIn("RuntimeError", failed_logs.first().error_message)
