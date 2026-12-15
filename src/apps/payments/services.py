"""Domain services for payment reference submission and manual creator verification (FR-070 to FR-076)."""
from django.conf import settings
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction

from apps.accounts.models import CustomerProfile
from apps.catalog.media_utils import validate_and_sanitize_image
from apps.inventory.services import deduct_reserved_stock
from apps.notifications.models import NotificationLog
from apps.notifications.services import notify_order_event
from apps.orders.models import Order, OrderQuote, OrderStatusHistory
from apps.store_settings.models import TaxInvoiceSettings

from .models import PaymentInstruction, PaymentSubmission, PaymentVerification


def get_active_payment_instructions() -> list[PaymentInstruction]:
    return list(PaymentInstruction.objects.filter(is_active=True))


@transaction.atomic
def submit_payment_reference(
    *,
    profile: CustomerProfile,
    order: Order,
    method: str,
    transaction_reference: str,
    evidence_image=None,
) -> PaymentSubmission:
    """Record a customer payment reference/screenshot. NEVER marks payment verified (FR-074)."""
    if order.customer_id != profile.pk:
        raise ValidationError("You do not have permission to submit payment for this order.")
    if order.status != Order.Status.AWAITING_PAYMENT:
        raise ValidationError(
            "Payment reference can only be submitted after you approve the final quote."
        )

    approved_quote = (
        order.quotes.filter(decision=OrderQuote.Decision.APPROVED).order_by("-version").first()
    )
    if approved_quote is None:
        raise ValidationError("No approved quote found for this order.")

    valid_methods = {choice[0] for choice in PaymentInstruction.Method.choices}
    if method not in valid_methods:
        raise ValidationError("Invalid payment method.")

    cleaned_ref = (transaction_reference or "").strip()
    if len(cleaned_ref) < 4:
        raise ValidationError("Please enter a valid transaction/UTR reference (at least 4 characters).")

    sanitized_evidence = None
    if evidence_image is not None:
        sanitized_evidence = validate_and_sanitize_image(
            evidence_image,
            max_bytes=getattr(settings, "CUSTOMISATION_IMAGE_MAX_BYTES", 5 * 1024 * 1024),
            max_width=getattr(settings, "CUSTOMISATION_IMAGE_MAX_WIDTH", 4000),
            max_height=getattr(settings, "CUSTOMISATION_IMAGE_MAX_HEIGHT", 4000),
        )

    submission = PaymentSubmission.objects.create(
        order=order,
        quote=approved_quote,
        method=method,
        transaction_reference=cleaned_ref,
        evidence_image=sanitized_evidence,
        status=PaymentSubmission.Status.PENDING,
    )

    old_status = order.status
    order.status = Order.Status.PAYMENT_UNDER_REVIEW
    order.save(update_fields=["status", "updated_at"])
    OrderStatusHistory.objects.create(
        order=order,
        old_status=old_status,
        new_status=Order.Status.PAYMENT_UNDER_REVIEW,
        note=f"Customer submitted payment reference ({submission.get_method_display()}); awaiting manual creator verification.",
        changed_by=profile.user,
    )
    return submission


@transaction.atomic
def verify_payment_submission(
    *,
    submission: PaymentSubmission,
    outcome: str,
    internal_note: str = "",
    verifier=None,
) -> PaymentVerification:
    """Authorized creator manually verifies or rejects a payment submission (FR-075, FR-076, D-030)."""
    if verifier is None or not getattr(verifier, "is_staff", False):
        raise PermissionDenied("Only an authorized administrator can verify payments.")
    if submission.status != PaymentSubmission.Status.PENDING:
        raise ValidationError("This payment submission has already been reviewed.")
    if outcome not in {
        PaymentVerification.Outcome.VERIFIED,
        PaymentVerification.Outcome.REJECTED,
    }:
        raise ValidationError("Invalid verification outcome.")

    verification = PaymentVerification.objects.create(
        submission=submission,
        outcome=outcome,
        verified_by=verifier,
        internal_note=(internal_note or "").strip(),
    )

    order = submission.order
    old_status = order.status

    if outcome == PaymentVerification.Outcome.VERIFIED:
        submission.status = PaymentSubmission.Status.VERIFIED
        submission.save(update_fields=["status"])

        # Permanently deduct reserved stock upon verified payment (D-030)
        if order.stock_reserved:
            for item in order.items.select_related("product").all():
                if item.product is not None:
                    deduct_reserved_stock(
                        product=item.product,
                        quantity=item.quantity,
                        reason=f"Payment verified for {order.order_reference}",
                        actor=verifier,
                        order_reference=order.order_reference,
                    )
            order.stock_reserved = False

        if not order.invoice_number:
            tax_cfg = TaxInvoiceSettings.get_solo()
            order.invoice_number = f"{tax_cfg.invoice_prefix}{order.order_reference}"

        order.status = Order.Status.PAYMENT_VERIFIED
        order.save(update_fields=["status", "stock_reserved", "invoice_number", "updated_at"])
        OrderStatusHistory.objects.create(
            order=order,
            old_status=old_status,
            new_status=Order.Status.PAYMENT_VERIFIED,
            note="Payment manually verified by creator.",
            changed_by=verifier,
        )
        notify_order_event(order=order, event_type=NotificationLog.EventType.PAYMENT_VERIFIED)
    else:
        submission.status = PaymentSubmission.Status.REJECTED
        submission.save(update_fields=["status"])

        order.status = Order.Status.AWAITING_PAYMENT
        order.save(update_fields=["status", "updated_at"])
        OrderStatusHistory.objects.create(
            order=order,
            old_status=old_status,
            new_status=Order.Status.AWAITING_PAYMENT,
            note="Submitted payment reference could not be verified; please re-check and submit a valid reference.",
            changed_by=verifier,
        )
        notify_order_event(order=order, event_type=NotificationLog.EventType.PAYMENT_REJECTED)

    return verification
