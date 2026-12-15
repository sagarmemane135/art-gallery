"""Secure image upload validation and EXIF stripping using Pillow (FR-032, FR-037, NFR-003, D-026)."""
import io
import uuid
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.utils import timezone
from PIL import Image, ImageOps, UnidentifiedImageError

ALLOWED_IMAGE_FORMATS = {"JPEG", "PNG", "WEBP"}
FORMAT_TO_EXT = {
    "JPEG": "jpg",
    "PNG": "png",
    "WEBP": "webp",
}


def _safe_uuid_upload_to(prefix: str, filename: str) -> str:
    now = timezone.now()
    ext = Path(filename).suffix.lower().lstrip(".")
    if ext not in {"jpg", "jpeg", "png", "webp"}:
        ext = "jpg"
    if ext == "jpeg":
        ext = "jpg"
    return f"{prefix}/{now:%Y}/{now:%m}/{uuid.uuid4().hex}.{ext}"


def product_image_upload_to(instance, filename: str) -> str:
    """Generate a non-guessable UUID storage path under media/products/YYYY/MM/."""
    return _safe_uuid_upload_to("products", filename)


def customisation_image_upload_to(instance, filename: str) -> str:
    """Generate a non-guessable UUID storage path under media/customisations/YYYY/MM/."""
    return _safe_uuid_upload_to("customisations", filename)


def payment_qr_upload_to(instance, filename: str) -> str:
    """Generate a non-guessable UUID storage path under media/payment_qr/YYYY/MM/."""
    return _safe_uuid_upload_to("payment_qr", filename)


def payment_evidence_upload_to(instance, filename: str) -> str:
    """Generate a non-guessable UUID storage path under media/payment_evidence/YYYY/MM/."""
    return _safe_uuid_upload_to("payment_evidence", filename)


def validate_and_sanitize_image(
    uploaded_file,
    *,
    max_bytes: int | None = None,
    max_width: int | None = None,
    max_height: int | None = None,
) -> ContentFile:
    """Validate file size, actual image content/format, dimensions, and strip EXIF metadata.

    Never trusts browser MIME types or file extensions. Rejects videos and non-image files.
    """
    max_bytes = (
        max_bytes
        if max_bytes is not None
        else getattr(settings, "PRODUCT_IMAGE_MAX_BYTES", 8 * 1024 * 1024)
    )
    max_width = (
        max_width
        if max_width is not None
        else getattr(settings, "PRODUCT_IMAGE_MAX_WIDTH", 6000)
    )
    max_height = (
        max_height
        if max_height is not None
        else getattr(settings, "PRODUCT_IMAGE_MAX_HEIGHT", 6000)
    )
    allowed_formats = getattr(settings, "PRODUCT_IMAGE_ALLOWED_FORMATS", ALLOWED_IMAGE_FORMATS)

    file_size = getattr(uploaded_file, "size", None)
    if file_size is not None and file_size > max_bytes:
        max_mb = max_bytes // (1024 * 1024)
        raise ValidationError(f"Image file is too large. Maximum allowed size is {max_mb} MB.")

    if hasattr(uploaded_file, "seek"):
        uploaded_file.seek(0)
    raw_bytes = uploaded_file.read()
    if hasattr(uploaded_file, "seek"):
        uploaded_file.seek(0)

    if len(raw_bytes) == 0:
        raise ValidationError("Uploaded file is empty.")
    if len(raw_bytes) > max_bytes:
        max_mb = max_bytes // (1024 * 1024)
        raise ValidationError(f"Image file is too large. Maximum allowed size is {max_mb} MB.")

    # Step 1: Verify image structure
    try:
        with Image.open(io.BytesIO(raw_bytes)) as img:
            img.verify()
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise ValidationError(
            "Invalid image file. Only JPEG, PNG, and WebP images are supported (videos are not allowed)."
        ) from exc

    # Step 2: Re-open, validate format & dimensions, transpose orientation, and re-encode without EXIF
    try:
        with Image.open(io.BytesIO(raw_bytes)) as img:
            fmt = (img.format or "").upper()
            if fmt not in allowed_formats:
                raise ValidationError(
                    "Unsupported image format. Please upload a JPEG, PNG, or WebP image."
                )

            width, height = img.size
            if width <= 0 or height <= 0:
                raise ValidationError("Image has invalid dimensions.")
            if width > max_width or height > max_height:
                raise ValidationError(
                    f"Image dimensions ({width}x{height}) exceed the maximum allowed ({max_width}x{max_height})."
                )

            transposed = ImageOps.exif_transpose(img)
            output = io.BytesIO()
            if fmt == "JPEG":
                if transposed.mode not in ("RGB", "L"):
                    transposed = transposed.convert("RGB")
                transposed.save(output, format="JPEG", quality=88, optimize=True)
            elif fmt == "PNG":
                transposed.save(output, format="PNG", optimize=True)
            else:
                transposed.save(output, format="WEBP", quality=88)
    except ValidationError:
        raise
    except (OSError, ValueError) as exc:
        raise ValidationError("Could not process the uploaded image.") from exc

    ext = FORMAT_TO_EXT.get(fmt, "jpg")
    return ContentFile(output.getvalue(), name=f"{uuid.uuid4().hex}.{ext}")
