"""Domain services for authenticated order preparation with server-side stock validation."""
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from apps.accounts.models import CustomerProfile
from apps.catalog.media_utils import validate_and_sanitize_image
from apps.catalog.models import Product, ProductOption
from apps.catalog.services import calculate_effective_price
from apps.inventory.models import InventoryItem

from .models import CustomisationRequest, OrderPrepItem


def _get_sellable_quantity(product: Product) -> int:
    try:
        return product.inventory.sellable_quantity
    except InventoryItem.DoesNotExist:
        return 0


def _validate_product_and_option(product: Product, option: ProductOption | None) -> None:
    if not product.is_published:
        raise ValidationError("This artwork is not currently available for ordering.")
    # Validates option belongs to product, is active, and has valid pricing
    calculate_effective_price(product, option)


@transaction.atomic
def add_to_order_prep(
    *,
    profile: CustomerProfile,
    product: Product,
    option: ProductOption | None = None,
    quantity: int = 1,
) -> OrderPrepItem:
    """Add or increment a prepared order item after validating availability and stock."""
    if quantity <= 0:
        raise ValidationError("Quantity must be at least 1.")
    _validate_product_and_option(product, option)

    existing = OrderPrepItem.objects.filter(
        customer=profile,
        product=product,
        option=option,
    ).first()

    other_qty_for_product = (
        OrderPrepItem.objects.filter(customer=profile, product=product)
        .exclude(pk=existing.pk if existing else None)
        .aggregate(total=Sum("quantity"))["total"]
        or 0
    )
    new_item_qty = (existing.quantity if existing else 0) + quantity
    total_requested_for_product = other_qty_for_product + new_item_qty

    sellable = _get_sellable_quantity(product)
    if sellable < total_requested_for_product:
        raise ValidationError(
            f"Only {sellable} cop{'y' if sellable == 1 else 'ies'} of '{product.name}' currently available."
        )

    if existing is not None:
        existing.quantity = new_item_qty
        existing.save(update_fields=["quantity", "updated_at"])
        return existing

    return OrderPrepItem.objects.create(
        customer=profile,
        product=product,
        option=option,
        quantity=new_item_qty,
    )


@transaction.atomic
def update_order_prep_quantity(
    *,
    profile: CustomerProfile,
    item_id: int,
    quantity: int,
) -> OrderPrepItem:
    """Update quantity of a customer's own prepared item with server-side stock validation."""
    if quantity <= 0:
        raise ValidationError("Quantity must be at least 1.")
    item = OrderPrepItem.objects.select_related("product", "option").get(
        pk=item_id,
        customer=profile,
    )
    _validate_product_and_option(item.product, item.option)

    other_qty_for_product = (
        OrderPrepItem.objects.filter(customer=profile, product=item.product)
        .exclude(pk=item.pk)
        .aggregate(total=Sum("quantity"))["total"]
        or 0
    )
    sellable = _get_sellable_quantity(item.product)
    if sellable < (other_qty_for_product + quantity):
        raise ValidationError(
            f"Only {sellable} cop{'y' if sellable == 1 else 'ies'} of '{item.product.name}' currently available."
        )

    item.quantity = quantity
    item.save(update_fields=["quantity", "updated_at"])
    return item


@transaction.atomic
def remove_order_prep_item(*, profile: CustomerProfile, item_id: int) -> None:
    item = OrderPrepItem.objects.get(pk=item_id, customer=profile)
    item.delete()


def get_order_prep_summary(profile: CustomerProfile) -> tuple[list[OrderPrepItem], Decimal]:
    """Return a customer's prepared items and server-calculated estimated subtotal (excluding shipping)."""
    items = list(
        OrderPrepItem.objects.filter(customer=profile)
        .select_related("product", "product__category", "product__inventory", "option")
        .prefetch_related("product__images")
    )
    subtotal = sum((item.line_total for item in items), Decimal("0.00"))
    return items, subtotal


@transaction.atomic
def submit_customisation_request(
    *,
    profile: CustomerProfile,
    product: Product,
    description: str,
    option: ProductOption | None = None,
    reference_image=None,
) -> CustomisationRequest:
    """Create a customisation request in `submitted` status after validating product and image."""
    if not product.is_published:
        raise ValidationError("This artwork is not currently available.")
    if not product.is_customisable:
        raise ValidationError("Customisation requests are not enabled for this artwork.")
    if option is not None:
        calculate_effective_price(product, option)

    cleaned_desc = (description or "").strip()
    if len(cleaned_desc) < 10:
        raise ValidationError("Please describe your customisation request (at least 10 characters).")

    sanitized_image = None
    if reference_image is not None:
        sanitized_image = validate_and_sanitize_image(
            reference_image,
            max_bytes=getattr(settings, "CUSTOMISATION_IMAGE_MAX_BYTES", 5 * 1024 * 1024),
            max_width=getattr(settings, "CUSTOMISATION_IMAGE_MAX_WIDTH", 4000),
            max_height=getattr(settings, "CUSTOMISATION_IMAGE_MAX_HEIGHT", 4000),
        )

    return CustomisationRequest.objects.create(
        customer=profile,
        product=product,
        option=option,
        description=cleaned_desc,
        reference_image=sanitized_image,
        status=CustomisationRequest.Status.SUBMITTED,
    )


@transaction.atomic
def review_customisation_request(
    *,
    customisation: CustomisationRequest,
    status: str,
    creator_response: str = "",
    reviewer=None,
) -> CustomisationRequest:
    """Record creator review decision and timestamp on a customisation request."""
    valid_statuses = {choice[0] for choice in CustomisationRequest.Status.choices}
    if status not in valid_statuses:
        raise ValidationError("Invalid customisation status.")
    customisation.status = status
    customisation.creator_response = (creator_response or "").strip()
    customisation.reviewed_by = reviewer
    customisation.reviewed_at = timezone.now()
    customisation.save(
        update_fields=["status", "creator_response", "reviewed_by", "reviewed_at", "updated_at"]
    )
    return customisation
