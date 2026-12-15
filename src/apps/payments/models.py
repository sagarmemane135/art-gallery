from decimal import Decimal
from urllib.parse import urlencode

from django.conf import settings
from django.db import models

from apps.catalog.media_utils import payment_evidence_upload_to, payment_qr_upload_to
from apps.orders.models import Order, OrderQuote


class PaymentInstruction(models.Model):
    """Admin-configurable Phase 1 payment receiving details (UPI QR/intent or Bank Transfer) (FR-070, FR-071)."""

    class Method(models.TextChoices):
        UPI = "upi", "UPI QR / Intent"
        BANK_TRANSFER = "bank_transfer", "Bank Transfer (NEFT / IMPS / UPI)"

    method = models.CharField(max_length=24, choices=Method.choices)
    display_name = models.CharField(max_length=120)

    # UPI fields
    upi_id = models.CharField(max_length=120, blank=True, help_text="e.g., studio@upi")
    payee_name = models.CharField(max_length=120, blank=True)
    qr_image = models.ImageField(upload_to=payment_qr_upload_to, blank=True, null=True)

    # Bank transfer fields
    bank_account_name = models.CharField(max_length=150, blank=True)
    bank_account_number = models.CharField(max_length=64, blank=True)
    bank_ifsc = models.CharField(max_length=20, blank=True)
    bank_name = models.CharField(max_length=120, blank=True)

    instructions = models.TextField(
        blank=True,
        help_text="Clear instructions shown to customers after quote approval.",
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["method", "display_name"]

    def build_upi_intent_uri(self, *, amount: Decimal, order_reference: str) -> str:
        """Build a standard UPI intent URI (launching it is never proof of payment per FR-074)."""
        if self.method != self.Method.UPI or not self.upi_id:
            return ""
        params = urlencode(
            {
                "pa": self.upi_id.strip(),
                "pn": (self.payee_name or self.display_name).strip(),
                "am": f"{amount:.2f}",
                "cu": "INR",
                "tn": f"Order {order_reference}",
            }
        )
        return f"upi://pay?{params}"

    def __str__(self) -> str:
        return f"{self.display_name} ({self.get_method_display()})"


class PaymentInstructionAuditLog(models.Model):
    """Audit trail for changes to payment receiving instructions (NFR-009, 06-SECURITY)."""

    instruction = models.ForeignKey(
        PaymentInstruction,
        on_delete=models.CASCADE,
        related_name="audit_logs",
    )
    action = models.CharField(max_length=32)
    summary = models.CharField(max_length=255)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="payment_instruction_changes",
    )
    changed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-changed_at"]

    def __str__(self) -> str:
        return f"{self.instruction.display_name}: {self.action} ({self.changed_at:%Y-%m-%d})"


class PaymentSubmission(models.Model):
    """Customer-submitted payment reference/evidence awaiting manual creator verification (FR-073, FR-074)."""

    class Status(models.TextChoices):
        PENDING = "pending", "Pending manual verification"
        VERIFIED = "verified", "Verified by creator"
        REJECTED = "rejected", "Rejected by creator"

    order = models.ForeignKey(
        Order,
        on_delete=models.PROTECT,
        related_name="payment_submissions",
    )
    quote = models.ForeignKey(
        OrderQuote,
        on_delete=models.PROTECT,
        related_name="payment_submissions",
    )
    method = models.CharField(max_length=24, choices=PaymentInstruction.Method.choices)
    transaction_reference = models.CharField(
        max_length=120,
        help_text="UTR, UPI reference number, or bank transfer reference.",
    )
    evidence_image = models.ImageField(
        upload_to=payment_evidence_upload_to,
        blank=True,
        null=True,
    )
    status = models.CharField(
        max_length=24,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-submitted_at"]

    def __str__(self) -> str:
        return f"{self.order.order_reference} — {self.transaction_reference} ({self.get_status_display()})"


class PaymentVerification(models.Model):
    """Manual creator verification record (FR-075, FR-076). Internal notes are never shown to customers."""

    class Outcome(models.TextChoices):
        VERIFIED = "verified", "Verified (funds received)"
        REJECTED = "rejected", "Rejected (not received / mismatch)"

    submission = models.ForeignKey(
        PaymentSubmission,
        on_delete=models.CASCADE,
        related_name="verifications",
    )
    outcome = models.CharField(max_length=24, choices=Outcome.choices)
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="payment_verifications",
    )
    verified_at = models.DateTimeField(auto_now_add=True)
    internal_note = models.TextField(
        blank=True,
        help_text="Internal creator reconciliation note. Never displayed to customers.",
    )

    class Meta:
        ordering = ["-verified_at"]

    def __str__(self) -> str:
        return f"{self.submission.order.order_reference}: {self.get_outcome_display()}"
