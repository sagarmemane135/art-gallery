from decimal import Decimal
import re
from urllib.parse import urlencode

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class TaxInvoiceSettings(models.Model):
    """Admin-configurable tax/GST and receipt/invoice settings (FR-104, FR-105, D-018, D-034).

    Defaults to non-GST (`gst_enabled=False`) so no tax rate or legal status is ever assumed.
    """

    business_legal_name = models.CharField(
        max_length=180,
        default="Art Gallery Studio",
        help_text="Business or creator name printed on receipts/invoices.",
    )
    business_address = models.TextField(
        blank=True,
        help_text="Business address printed on receipts/invoices (optional).",
    )
    gst_enabled = models.BooleanField(
        default=False,
        help_text="Disabled by default (non-GST Order Receipt). Enable only if GST applies to your business.",
    )
    gstin = models.CharField(
        max_length=20,
        blank=True,
        help_text="Optional GSTIN printed on invoices only when GST is enabled.",
    )
    tax_label = models.CharField(
        max_length=40,
        default="GST",
        blank=True,
        help_text="Tax label shown on quotes/invoices when GST is enabled.",
    )
    tax_rate_percent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00")), MaxValueValidator(Decimal("100.00"))],
        help_text="Configured tax rate (%) applied only when GST is enabled.",
    )
    document_title_non_gst = models.CharField(max_length=80, default="Order Receipt")
    document_title_gst = models.CharField(max_length=80, default="Tax Invoice")
    invoice_prefix = models.CharField(max_length=20, default="INV-")
    footer_note = models.TextField(
        blank=True,
        help_text="Optional owner-provided footer wording printed on receipts/invoices.",
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Tax & Invoice Settings"
        verbose_name_plural = "Tax & Invoice Settings"

    @classmethod
    def get_solo(cls) -> "TaxInvoiceSettings":
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    def __str__(self) -> str:
        mode = f"GST {self.tax_rate_percent}%" if self.gst_enabled else "Non-GST (Order Receipt)"
        return f"{self.business_legal_name} — {mode}"


class TaxInvoiceSettingsAuditLog(models.Model):
    """Immutable audit log of administrative changes to tax/invoice settings (NFR-009)."""

    settings_record = models.ForeignKey(
        TaxInvoiceSettings,
        on_delete=models.CASCADE,
        related_name="audit_logs",
    )
    changed_fields = models.CharField(max_length=255)
    summary = models.TextField()
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="tax_settings_changes",
    )
    changed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-changed_at"]

    def __str__(self) -> str:
        return f"Tax settings change ({self.changed_at:%Y-%m-%d %H:%M})"


class StoreProfileSettings(models.Model):
    """Admin-configurable store identity, homepage copy, and WhatsApp support link (FR-005, FR-082, FR-103, FR-107)."""

    store_name = models.CharField(max_length=120, default="Art Gallery")
    hero_eyebrow = models.CharField(max_length=120, default="Creator-Led Art Gallery · India")
    hero_heading = models.CharField(max_length=160, default="Original Handmade Artworks")
    hero_subheading = models.TextField(
        default=(
            "Discover original paintings, prints, and customisable pieces crafted by our studio. "
            "Every order receives a personal creator quote confirming final shipping and total before payment."
        )
    )
    support_email = models.EmailField(blank=True)
    support_phone = models.CharField(max_length=25, blank=True)
    whatsapp_number = models.CharField(
        max_length=20,
        blank=True,
        help_text="Digits with country code, e.g., 919876543210 (used for WhatsApp click-to-chat support).",
    )
    whatsapp_default_message = models.CharField(
        max_length=255,
        default="Hello! I have a question about an artwork or order on Art Gallery.",
    )
    support_hours_note = models.CharField(
        max_length=160,
        blank=True,
        help_text="Optional note such as 'Mon–Sat, 10 AM – 6 PM IST'.",
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Store Profile & Support Settings"
        verbose_name_plural = "Store Profile & Support Settings"

    @classmethod
    def get_solo(cls) -> "StoreProfileSettings":
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    def whatsapp_support_url(self, custom_message: str | None = None) -> str:
        digits = re.sub(r"\D+", "", self.whatsapp_number or "")
        if not digits:
            return ""
        text = (custom_message or self.whatsapp_default_message or "").strip()
        if text:
            return f"https://wa.me/{digits}?{urlencode({'text': text})}"
        return f"https://wa.me/{digits}"

    def __str__(self) -> str:
        return self.store_name
