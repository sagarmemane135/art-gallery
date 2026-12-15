from django.db import models


class NotificationLog(models.Model):
    """Audit log of outbound customer notifications with masked recipients (FR-090 to FR-093)."""

    class EventType(models.TextChoices):
        ORDER_SUBMITTED = "order_submitted", "Order request submitted"
        QUOTE_ISSUED = "quote_issued", "Final quote issued"
        PAYMENT_VERIFIED = "payment_verified", "Payment verified"
        PAYMENT_REJECTED = "payment_rejected", "Payment rejected"
        ORDER_SHIPPED = "order_shipped", "Order shipped"

    class Channel(models.TextChoices):
        EMAIL = "email", "Email"
        WHATSAPP = "whatsapp", "WhatsApp"

    class Status(models.TextChoices):
        SENT = "sent", "Sent"
        FAILED = "failed", "Failed"
        SKIPPED = "skipped", "Skipped"

    event_type = models.CharField(max_length=32, choices=EventType.choices, db_index=True)
    channel = models.CharField(max_length=16, choices=Channel.choices)
    order_reference = models.CharField(max_length=32, db_index=True)
    recipient_masked = models.CharField(max_length=120)
    status = models.CharField(max_length=16, choices=Status.choices, db_index=True)
    error_message = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.order_reference} [{self.event_type}/{self.channel}: {self.status}]"
