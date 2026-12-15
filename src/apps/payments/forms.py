from django import forms
from django.conf import settings

from apps.catalog.media_utils import validate_and_sanitize_image

from .models import PaymentInstruction, PaymentVerification


class PaymentSubmissionForm(forms.Form):
    method = forms.ChoiceField(
        label="Payment method used",
        choices=PaymentInstruction.Method.choices,
    )
    transaction_reference = forms.CharField(
        label="Transaction / UTR / UPI reference number",
        min_length=4,
        max_length=120,
        widget=forms.TextInput(attrs={"placeholder": "e.g., 432109876543"}),
    )
    evidence_image = forms.FileField(
        label="Payment screenshot (optional — JPEG, PNG, or WebP, max 5 MB)",
        required=False,
        widget=forms.ClearableFileInput(attrs={"accept": "image/*"}),
    )

    def clean_evidence_image(self):
        uploaded = self.cleaned_data.get("evidence_image")
        if uploaded:
            return validate_and_sanitize_image(
                uploaded,
                max_bytes=getattr(settings, "CUSTOMISATION_IMAGE_MAX_BYTES", 5 * 1024 * 1024),
                max_width=getattr(settings, "CUSTOMISATION_IMAGE_MAX_WIDTH", 4000),
                max_height=getattr(settings, "CUSTOMISATION_IMAGE_MAX_HEIGHT", 4000),
            )
        return None


class ManualPaymentVerificationForm(forms.Form):
    outcome = forms.ChoiceField(
        label="Verification outcome",
        choices=PaymentVerification.Outcome.choices,
    )
    internal_note = forms.CharField(
        label="Internal reconciliation note (never shown to customer)",
        required=False,
        max_length=1000,
        widget=forms.Textarea(attrs={"rows": 3}),
    )
