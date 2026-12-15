"""Notification channel adapters (FR-091, FR-092, D-035).

Phase 1 sends transactional emails via Django's configured EMAIL_BACKEND.
WhatsApp automation is intentionally stubbed as skipped until a paid provider is approved.
"""
from django.conf import settings
from django.core.mail import send_mail


class EmailNotificationAdapter:
    def send(self, *, recipient_email: str, subject: str, body: str) -> None:
        send_mail(
            subject=subject,
            message=body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[recipient_email],
            fail_silently=False,
        )


class WhatsAppAutomationAdapter:
    """Placeholder adapter for future WhatsApp Business API automation (not configured in Phase 1)."""

    def is_configured(self) -> bool:
        return False

    def send(self, *, recipient_phone: str, body: str) -> None:
        raise NotImplementedError("Automated WhatsApp messaging is not configured in Phase 1.")
