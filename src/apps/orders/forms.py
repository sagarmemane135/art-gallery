from decimal import Decimal

from django import forms
from django.conf import settings

from apps.accounts.models import CustomerAddress, CustomerProfile
from apps.catalog.media_utils import validate_and_sanitize_image
from apps.catalog.models import Product, ProductOption
from apps.orders.models import CustomisationRequest


class CustomisationRequestForm(forms.Form):
    option = forms.ModelChoiceField(
        queryset=ProductOption.objects.none(),
        required=False,
        empty_label="No frame / add-on (base artwork only)",
        label="Optional framing or add-on",
    )
    description = forms.CharField(
        label="Customisation details",
        min_length=10,
        max_length=2000,
        widget=forms.Textarea(
            attrs={
                "rows": 5,
                "placeholder": "Describe colours, text, framing preferences, or special requests...",
            }
        ),
    )
    reference_image = forms.FileField(
        label="Reference image (optional — JPEG, PNG, or WebP, max 5 MB)",
        required=False,
        widget=forms.ClearableFileInput(attrs={"accept": "image/*"}),
    )

    def __init__(self, *args, product: Product, **kwargs):
        super().__init__(*args, **kwargs)
        active_options = product.options.filter(is_active=True).order_by(
            "display_order", "label", "value"
        )
        if active_options.exists():
            self.fields["option"].queryset = active_options
        else:
            self.fields.pop("option")

    def clean_reference_image(self):
        uploaded = self.cleaned_data.get("reference_image")
        if uploaded:
            return validate_and_sanitize_image(
                uploaded,
                max_bytes=getattr(settings, "CUSTOMISATION_IMAGE_MAX_BYTES", 5 * 1024 * 1024),
                max_width=getattr(settings, "CUSTOMISATION_IMAGE_MAX_WIDTH", 4000),
                max_height=getattr(settings, "CUSTOMISATION_IMAGE_MAX_HEIGHT", 4000),
            )
        return None


class CustomisationClarificationReplyForm(forms.Form):
    message = forms.CharField(
        label="Your reply to the creator",
        min_length=2,
        max_length=2000,
        widget=forms.Textarea(
            attrs={
                "rows": 3,
                "placeholder": "Share your clarification or updated details...",
            }
        ),
    )
    reference_image = forms.FileField(
        label="Updated reference photo (optional — JPEG, PNG, or WebP, max 5 MB)",
        required=False,
        widget=forms.ClearableFileInput(attrs={"accept": "image/*"}),
    )

    def clean_reference_image(self):
        uploaded = self.cleaned_data.get("reference_image")
        if uploaded:
            return validate_and_sanitize_image(
                uploaded,
                max_bytes=getattr(settings, "CUSTOMISATION_IMAGE_MAX_BYTES", 5 * 1024 * 1024),
                max_width=getattr(settings, "CUSTOMISATION_IMAGE_MAX_WIDTH", 4000),
                max_height=getattr(settings, "CUSTOMISATION_IMAGE_MAX_HEIGHT", 4000),
            )
        return None


class OrderSubmissionForm(forms.Form):
    address = forms.ModelChoiceField(
        queryset=CustomerAddress.objects.none(),
        label="Delivery address (India)",
        empty_label=None,
    )
    customisations = forms.ModelMultipleChoiceField(
        queryset=CustomisationRequest.objects.none(),
        required=False,
        label="Link existing customisation request(s) (optional)",
        widget=forms.CheckboxSelectMultiple,
    )
    customer_note = forms.CharField(
        label="Order notes for the creator (optional)",
        required=False,
        max_length=1000,
        widget=forms.Textarea(
            attrs={
                "rows": 3,
                "placeholder": "Delivery preferences, gifting notes, or timing requests...",
            }
        ),
    )

    def __init__(self, *args, profile: CustomerProfile, **kwargs):
        super().__init__(*args, **kwargs)
        addresses = CustomerAddress.objects.filter(customer=profile)
        self.fields["address"].queryset = addresses
        default_addr = addresses.filter(is_default=True).first() or addresses.first()
        if default_addr and not self.is_bound:
            self.fields["address"].initial = default_addr

        unlinked = CustomisationRequest.objects.filter(
            customer=profile,
            order__isnull=True,
        ).select_related("product")
        if unlinked.exists():
            self.fields["customisations"].queryset = unlinked
        else:
            self.fields.pop("customisations")


class IssueQuoteForm(forms.Form):
    shipping_amount = forms.DecimalField(
        label="Shipping charge (INR)",
        min_value=Decimal("0.00"),
        max_digits=10,
        decimal_places=2,
        initial=Decimal("0.00"),
        help_text="Customer-paid shipping amount within India.",
    )
    extra_charges_amount = forms.DecimalField(
        label="Customisation / other charges (INR)",
        min_value=Decimal("0.00"),
        max_digits=10,
        decimal_places=2,
        initial=Decimal("0.00"),
        required=False,
        help_text="Optional customisation or special packaging adjustment.",
    )
    validity_hours = forms.IntegerField(
        label="Quote validity (hours)",
        min_value=1,
        max_value=720,
        initial=72,
        help_text="Default 72 hours (3 days). Adjustable per quote (1–720 hours).",
    )
    notes = forms.CharField(
        label="Quote notes for customer (optional)",
        required=False,
        max_length=1000,
        widget=forms.Textarea(attrs={"rows": 3}),
    )
