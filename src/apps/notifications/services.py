"""Failure-isolated notification dispatcher for order lifecycle events (FR-090 to FR-093)."""
import logging

from django.template.loader import render_to_string

from .adapters import EmailNotificationAdapter
from .models import NotificationLog

logger = logging.getLogger(__name__)

EVENT_TEMPLATES: dict[str, tuple[str, str]] = {
    NotificationLog.EventType.ORDER_SUBMITTED: (
        "Order request received ({order_reference}) — {store_name}",
        "notifications/emails/order_submitted.txt",
    ),
    NotificationLog.EventType.QUOTE_ISSUED: (
        "Final quote ready for {order_reference} — {store_name}",
        "notifications/emails/quote_issued.txt",
    ),
    NotificationLog.EventType.PAYMENT_VERIFIED: (
        "Payment verified for {order_reference} — {store_name}",
        "notifications/emails/payment_verified.txt",
    ),
    NotificationLog.EventType.PAYMENT_REJECTED: (
        "Action needed: payment reference for {order_reference} — {store_name}",
        "notifications/emails/payment_rejected.txt",
    ),
    NotificationLog.EventType.ORDER_SHIPPED: (
        "Your order {order_reference} has shipped — {store_name}",
        "notifications/emails/order_shipped.txt",
    ),
}


def mask_email(email: str) -> str:
    """Mask email address so operational logs do not store raw customer PII."""
    email = (email or "").strip()
    if "@" not in email:
        return "***"
    local, domain = email.split("@", 1)
    prefix = local[:2] if len(local) >= 2 else local[:1]
    return f"{prefix}***@{domain}"


def notify_order_event(*, order, event_type: str, quote=None, shipment=None) -> NotificationLog | None:
    """Send a customer email for an order lifecycle event without ever raising into the caller."""
    template_info = EVENT_TEMPLATES.get(event_type)
    if template_info is None:
        return None

    from apps.store_settings.models import StoreProfileSettings

    store_profile = StoreProfileSettings.get_solo()
    store_name = store_profile.store_name or "Art Gallery"
    whatsapp_url = store_profile.whatsapp_support_url(
        custom_message=f"Hello! I need help with order {order.order_reference}."
    )

    recipient_email = getattr(order.customer.user, "email", "")
    masked = mask_email(recipient_email)
    if not recipient_email:
        return NotificationLog.objects.create(
            event_type=event_type,
            channel=NotificationLog.Channel.EMAIL,
            order_reference=order.order_reference,
            recipient_masked=masked,
            status=NotificationLog.Status.SKIPPED,
            error_message="No customer email address.",
        )

    subject_tpl, template_name = template_info
    subject = subject_tpl.format(order_reference=order.order_reference, store_name=store_name)
    body = render_to_string(
        template_name,
        {
            "order": order,
            "quote": quote,
            "shipment": shipment,
            "store_name": store_name,
            "whatsapp_url": whatsapp_url,
        },
    )

    adapter = EmailNotificationAdapter()
    try:
        adapter.send(recipient_email=recipient_email, subject=subject, body=body)
        status = NotificationLog.Status.SENT
        error_msg = ""
    except Exception as exc:  # noqa: BLE001 — FR-093 requires delivery failure isolation
        logger.warning(
            "Email notification failed for order=%s event=%s error=%s",
            order.order_reference,
            event_type,
            type(exc).__name__,
        )
        status = NotificationLog.Status.FAILED
        error_msg = f"{type(exc).__name__}: {str(exc)[:180]}"

    return NotificationLog.objects.create(
        event_type=event_type,
        channel=NotificationLog.Channel.EMAIL,
        order_reference=order.order_reference,
        recipient_masked=masked,
        status=status,
        error_message=error_msg,
    )
