from django import forms
from django.conf import settings

from apps.catalog.media_utils import validate_and_sanitize_image
from apps.catalog.models import Product, ProductOption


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
