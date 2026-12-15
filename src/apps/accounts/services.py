"""Domain services for customer accounts, email verification, and address management."""
from django.conf import settings
from django.core.cache import cache
from django.core.mail import send_mail
from django.core.signing import BadSignature, SignatureExpired, TimestampSigner
from django.db import transaction
from django.http import HttpRequest
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode

from .models import CustomerAddress, CustomerProfile, User
from .validators import normalize_email

EMAIL_VERIFICATION_SALT = "accounts.email_verification"


def get_client_ip(request: HttpRequest) -> str:
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "unknown")


def is_rate_limited(scope: str, identifier: str, *, limit: int, window_seconds: int) -> bool:
    """Simple fixed-window cache rate limiter for auth endpoints."""
    cache_key = f"rl:{scope}:{identifier}"
    count = cache.get(cache_key)
    if count is None:
        cache.set(cache_key, 1, timeout=window_seconds)
        return False
    if count >= limit:
        return True
    try:
        cache.incr(cache_key)
    except ValueError:
        cache.set(cache_key, count + 1, timeout=window_seconds)
    return False


def ensure_profile(user: User) -> CustomerProfile:
    profile, _ = CustomerProfile.objects.get_or_create(user=user)
    return profile


def make_email_verification_token(user: User) -> tuple[str, str]:
    signer = TimestampSigner(salt=EMAIL_VERIFICATION_SALT)
    uidb64 = urlsafe_base64_encode(force_bytes(user.pk))
    token = signer.sign(f"{user.pk}:{user.email}")
    return uidb64, token


def send_verification_email(user: User, request: HttpRequest) -> None:
    uidb64, token = make_email_verification_token(user)
    verify_path = reverse("accounts:verify_email", kwargs={"uidb64": uidb64, "token": token})
    verify_url = request.build_absolute_uri(verify_path)
    context = {
        "user": user,
        "verify_url": verify_url,
    }
    subject = "Verify your email — Art Gallery"
    body = render_to_string("accounts/emails/verify_email.txt", context)
    send_mail(
        subject=subject,
        message=body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=False,
    )


@transaction.atomic
def register_customer(
    *,
    email: str,
    password: str,
    display_name: str = "",
    phone_number: str = "",
    whatsapp_number: str = "",
    request: HttpRequest | None = None,
) -> User:
    normalized = normalize_email(email)
    user = User.objects.create_user(
        email=normalized,
        password=password,
        is_active=True,
        email_verified=False,
    )
    CustomerProfile.objects.create(
        user=user,
        display_name=display_name.strip(),
        phone_number=phone_number.strip(),
        whatsapp_number=whatsapp_number.strip(),
    )
    if request is not None:
        send_verification_email(user, request)
    return user


def verify_email_token(uidb64: str, token: str) -> User | None:
    try:
        user_id = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=user_id, is_active=True)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        return None

    signer = TimestampSigner(salt=EMAIL_VERIFICATION_SALT)
    max_age = getattr(settings, "EMAIL_VERIFICATION_TIMEOUT_SECONDS", 86400)
    try:
        unsigned = signer.unsign(token, max_age=max_age)
    except (BadSignature, SignatureExpired):
        return None

    if unsigned != f"{user.pk}:{user.email}":
        return None

    if not user.email_verified:
        user.email_verified = True
        user.save(update_fields=["email_verified"])
    return user


@transaction.atomic
def save_customer_address(
    *,
    profile: CustomerProfile,
    address: CustomerAddress,
) -> CustomerAddress:
    """Save an address and guarantee at most one default address per customer."""
    address.customer = profile
    existing_others = CustomerAddress.objects.filter(customer=profile)
    if address.pk:
        existing_others = existing_others.exclude(pk=address.pk)

    if not existing_others.exists():
        address.is_default = True
    elif address.is_default:
        existing_others.filter(is_default=True).update(is_default=False)

    address.save()
    return address


@transaction.atomic
def set_default_address(*, profile: CustomerProfile, address_id: int) -> CustomerAddress:
    """Mark one of the customer's own addresses as default."""
    address = CustomerAddress.objects.get(pk=address_id, customer=profile)
    CustomerAddress.objects.filter(customer=profile, is_default=True).exclude(
        pk=address.pk
    ).update(is_default=False)
    if not address.is_default:
        address.is_default = True
        address.save(update_fields=["is_default", "updated_at"])
    return address


@transaction.atomic
def delete_customer_address(*, profile: CustomerProfile, address_id: int) -> None:
    """Delete one of the customer's own addresses and promote another default if needed."""
    address = CustomerAddress.objects.get(pk=address_id, customer=profile)
    was_default = address.is_default
    address.delete()
    if was_default:
        replacement = CustomerAddress.objects.filter(customer=profile).order_by("-updated_at").first()
        if replacement:
            replacement.is_default = True
            replacement.save(update_fields=["is_default", "updated_at"])
