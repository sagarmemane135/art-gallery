"""Validation helpers for customer accounts.

Note (FR-012): Disposable/temporary email blocking uses a maintained local domain
blocklist (plus optional `DJANGO_DISPOSABLE_EMAIL_EXTRA_DOMAINS`). No static list
provides 100% detection; this logic is intentionally isolated so it can be updated
or replaced with an approved provider later.
"""
import re

from django.conf import settings
from django.core.exceptions import ValidationError

DISPOSABLE_EMAIL_DOMAINS: frozenset[str] = frozenset(
    {
        "10minutemail.com",
        "10minutemail.net",
        "burnermail.io",
        "dispostable.com",
        "emailondeck.com",
        "fakeinbox.com",
        "getairmail.com",
        "getnada.com",
        "grr.la",
        "guerrillamail.biz",
        "guerrillamail.com",
        "guerrillamail.de",
        "guerrillamail.info",
        "guerrillamail.net",
        "guerrillamail.org",
        "guerrillamailblock.com",
        "harakirimail.com",
        "maildrop.cc",
        "mailinator.com",
        "mailnesia.com",
        "mintemail.com",
        "mohmal.com",
        "mytemp.email",
        "sharklasers.com",
        "spam4.me",
        "temp-mail.io",
        "temp-mail.org",
        "tempail.com",
        "tempmail.com",
        "tempmail.net",
        "tempmailo.com",
        "throwawaymail.com",
        "trashmail.com",
        "trashmail.me",
        "yopmail.com",
        "yopmail.fr",
        "yopmail.net",
    }
)

_INDIAN_PIN_RE = re.compile(r"^[1-9][0-9]{5}$")
_PHONE_RE = re.compile(r"^\+?[0-9]{10,15}$")


def normalize_email(email: str) -> str:
    """Normalize email by trimming whitespace and lowercasing."""
    return (email or "").strip().lower()


def get_blocked_disposable_domains() -> set[str]:
    extra = getattr(settings, "DISPOSABLE_EMAIL_EXTRA_DOMAINS", [])
    return set(DISPOSABLE_EMAIL_DOMAINS) | {d.strip().lower() for d in extra if d.strip()}


def is_disposable_email(email: str) -> bool:
    """Return True if the email's domain (or a parent domain) is in the disposable blocklist."""
    normalized = normalize_email(email)
    if "@" not in normalized:
        return False
    domain = normalized.rsplit("@", 1)[1]
    blocked = get_blocked_disposable_domains()
    if domain in blocked:
        return True
    parts = domain.split(".")
    for i in range(1, len(parts) - 1):
        parent = ".".join(parts[i:])
        if parent in blocked:
            return True
    return False


def validate_non_disposable_email(value: str) -> None:
    if is_disposable_email(value):
        raise ValidationError(
            "Disposable or temporary email addresses are not permitted. Please use a permanent email address."
        )


def validate_indian_postal_code(value: str) -> None:
    cleaned = (value or "").strip()
    if not _INDIAN_PIN_RE.match(cleaned):
        raise ValidationError("Enter a valid 6-digit Indian PIN code (e.g., 411001).")


def validate_optional_phone(value: str) -> None:
    cleaned = re.sub(r"[\s\-()]+", "", (value or "").strip())
    if not cleaned:
        return
    if not _PHONE_RE.match(cleaned):
        raise ValidationError("Enter a valid phone number (10 to 15 digits, optional leading +).")
