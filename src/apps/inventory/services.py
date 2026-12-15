"""Transactional inventory services enforcing D-030 (reserve on quote, deduct on verified payment)."""
from django.core.exceptions import ValidationError
from django.db import transaction

from apps.catalog.models import Product

from .models import InventoryItem, StockMovement


def get_or_create_inventory(product: Product) -> InventoryItem:
    item, _ = InventoryItem.objects.get_or_create(product=product)
    return item


def has_sufficient_stock(product: Product, quantity: int) -> bool:
    if quantity <= 0:
        return False
    try:
        item = product.inventory
    except InventoryItem.DoesNotExist:
        return False
    return item.sellable_quantity >= quantity


@transaction.atomic
def adjust_stock(
    *,
    product: Product,
    new_available_quantity: int,
    reason: str,
    actor=None,
) -> InventoryItem:
    """Adjust total on-hand stock while ensuring it never drops below reserved_quantity."""
    if new_available_quantity < 0:
        raise ValidationError("Available stock quantity cannot be negative.")
    if not (reason or "").strip():
        raise ValidationError("A reason is required for stock adjustments.")

    item, _ = InventoryItem.objects.select_for_update().get_or_create(product=product)
    if new_available_quantity < item.reserved_quantity:
        raise ValidationError(
            f"Cannot set on-hand stock ({new_available_quantity}) below currently reserved quantity ({item.reserved_quantity})."
        )

    delta = new_available_quantity - item.available_quantity
    if delta != 0:
        item.available_quantity = new_available_quantity
        item.save(update_fields=["available_quantity", "updated_at"])
        StockMovement.objects.create(
            inventory_item=item,
            movement_type=StockMovement.MovementType.MANUAL_ADJUSTMENT,
            quantity_delta=delta,
            reason=reason.strip(),
            created_by=actor,
        )
    return item


@transaction.atomic
def reserve_stock(
    *,
    product: Product,
    quantity: int,
    reason: str,
    actor=None,
    order_reference: str = "",
) -> InventoryItem:
    """Reserve sellable stock when creator issues a final quote (D-030)."""
    if quantity <= 0:
        raise ValidationError("Reservation quantity must be positive.")

    item, _ = InventoryItem.objects.select_for_update().get_or_create(product=product)
    if item.sellable_quantity < quantity:
        raise ValidationError(
            f"Insufficient sellable stock for '{product.name}' (requested {quantity}, available {item.sellable_quantity})."
        )

    item.reserved_quantity += quantity
    item.save(update_fields=["reserved_quantity", "updated_at"])
    StockMovement.objects.create(
        inventory_item=item,
        movement_type=StockMovement.MovementType.RESERVE,
        quantity_delta=quantity,
        reason=(reason or "Reserved for quote").strip(),
        order_reference=order_reference,
        created_by=actor,
    )
    return item


@transaction.atomic
def release_stock(
    *,
    product: Product,
    quantity: int,
    reason: str,
    actor=None,
    order_reference: str = "",
) -> InventoryItem:
    """Release reserved stock when a quote is rejected or expires (D-030)."""
    if quantity <= 0:
        raise ValidationError("Release quantity must be positive.")

    item = InventoryItem.objects.select_for_update().get(product=product)
    if item.reserved_quantity < quantity:
        raise ValidationError(
            f"Cannot release {quantity} copies when only {item.reserved_quantity} are reserved."
        )

    item.reserved_quantity -= quantity
    item.save(update_fields=["reserved_quantity", "updated_at"])
    StockMovement.objects.create(
        inventory_item=item,
        movement_type=StockMovement.MovementType.RELEASE,
        quantity_delta=-quantity,
        reason=(reason or "Quote reservation released").strip(),
        order_reference=order_reference,
        created_by=actor,
    )
    return item


@transaction.atomic
def deduct_reserved_stock(
    *,
    product: Product,
    quantity: int,
    reason: str,
    actor=None,
    order_reference: str = "",
) -> InventoryItem:
    """Permanently deduct reserved stock once payment is manually verified (D-030)."""
    if quantity <= 0:
        raise ValidationError("Deduction quantity must be positive.")

    item = InventoryItem.objects.select_for_update().get(product=product)
    if item.reserved_quantity < quantity:
        raise ValidationError(
            f"Cannot deduct {quantity} reserved copies when only {item.reserved_quantity} are reserved."
        )
    if item.available_quantity < quantity:
        raise ValidationError("Insufficient on-hand stock for deduction.")

    item.reserved_quantity -= quantity
    item.available_quantity -= quantity
    item.save(update_fields=["available_quantity", "reserved_quantity", "updated_at"])
    StockMovement.objects.create(
        inventory_item=item,
        movement_type=StockMovement.MovementType.DEDUCT,
        quantity_delta=-quantity,
        reason=(reason or "Payment verified stock deduction").strip(),
        order_reference=order_reference,
        created_by=actor,
    )
    return item
