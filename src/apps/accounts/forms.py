from django import forms
from django.contrib.auth import authenticate, password_validation
from django.core.exceptions import ValidationError

from .models import CustomerAddress, CustomerProfile, User
from .validators import (
    normalize_email,
    validate_non_disposable_email,
    validate_optional_phone,
)


class CustomerRegistrationForm(forms.Form):
    email = forms.EmailField(
        label="Email address",
        max_length=254,
        widget=forms.EmailInput(attrs={"autocomplete": "email", "placeholder": "you@example.com"}),
    )
    display_name = forms.CharField(
        label="Full name",
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={"autocomplete": "name"}),
    )
    phone_number = forms.CharField(
        label="Phone number (optional)",
        max_length=20,
        required=False,
        validators=[validate_optional_phone],
        widget=forms.TextInput(attrs={"autocomplete": "tel", "placeholder": "+91 98765 43210"}),
    )
    whatsapp_number = forms.CharField(
        label="WhatsApp number (optional)",
        max_length=20,
        required=False,
        validators=[validate_optional_phone],
        widget=forms.TextInput(attrs={"placeholder": "+91 98765 43210"}),
    )
    password1 = forms.CharField(
        label="Password",
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )
    password2 = forms.CharField(
        label="Confirm password",
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )

    def clean_email(self) -> str:
        email = normalize_email(self.cleaned_data.get("email", ""))
        validate_non_disposable_email(email)
        if User.objects.filter(email=email).exists():
            raise ValidationError("An account with this email address already exists.")
        return email

    def clean(self):
        cleaned = super().clean()
        p1 = cleaned.get("password1")
        p2 = cleaned.get("password2")
        if p1 and p2 and p1 != p2:
            self.add_error("password2", "The two password fields did not match.")
        elif p1:
            try:
                password_validation.validate_password(p1)
            except ValidationError as exc:
                self.add_error("password1", exc)
        return cleaned


class CustomerLoginForm(forms.Form):
    email = forms.EmailField(
        label="Email address",
        max_length=254,
        widget=forms.EmailInput(attrs={"autocomplete": "email"}),
    )
    password = forms.CharField(
        label="Password",
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
    )

    def __init__(self, request=None, *args, **kwargs):
        self.request = request
        self.user_cache: User | None = None
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned = super().clean()
        email = normalize_email(cleaned.get("email", ""))
        password = cleaned.get("password")
        if email and password:
            user = authenticate(self.request, username=email, password=password)
            if user is None:
                raise ValidationError("Invalid email address or password.")
            if not user.email_verified:
                raise ValidationError(
                    "Please verify your email address before signing in. "
                    "You can request a new verification link below.",
                    code="email_unverified",
                )
            self.user_cache = user
        return cleaned

    def get_user(self) -> User | None:
        return self.user_cache


class ResendVerificationForm(forms.Form):
    email = forms.EmailField(
        label="Email address",
        max_length=254,
        widget=forms.EmailInput(attrs={"autocomplete": "email"}),
    )

    def clean_email(self) -> str:
        return normalize_email(self.cleaned_data.get("email", ""))


class CustomerProfileForm(forms.ModelForm):
    class Meta:
        model = CustomerProfile
        fields = ["display_name", "phone_number", "whatsapp_number"]
        labels = {
            "display_name": "Full name",
            "phone_number": "Phone number (optional)",
            "whatsapp_number": "WhatsApp number (optional)",
        }


class CustomerAddressForm(forms.ModelForm):
    class Meta:
        model = CustomerAddress
        fields = [
            "recipient_name",
            "address_line_1",
            "address_line_2",
            "landmark",
            "city",
            "state",
            "postal_code",
            "is_default",
        ]
        labels = {
            "recipient_name": "Recipient name",
            "address_line_1": "Address line 1",
            "address_line_2": "Address line 2 (optional)",
            "landmark": "Landmark (optional)",
            "city": "City",
            "state": "State",
            "postal_code": "PIN code (6 digits, India)",
            "is_default": "Set as default delivery address",
        }
