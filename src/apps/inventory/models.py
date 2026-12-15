from django.conf import settings
from django.db import models
from django.db.models import F, Q


class InventoryItem(models.Model):
    """Quantity-based stock record per Product (FR-035, FR-036, D-006, D-030)."""

    product = models.OneToOneField(
        "catalog.Product",
        on_delete=models.CASCADE,
        related_name="inventory",
    )
    available_quantity = models.PositiveIntegerField(
        default=0,
        help_text="Total physical copies on hand (including copies reserved by active quotes).",
    )
    reserved_quantity = models.PositiveIntegerField(
        default=0,
        help_text="Copies currently reserved by active seller quotes.",
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["product__name"]
        constraints = [
            models.CheckConstraint(
                condition=Q(reserved_quantity__lte=F("available_quantity")),
                name="inventory_reserved_lte_available",
            )
        ]

    @property
    def sellable_quantity(self) -> int:
        return max(self.available_quantity - self.reserved_quantity, 0)

    def __str__(self) -> str:
        return f"{self.product.name} (sellable: {self.sellable_quantity} / on-hand: {self.available_quantity})"


class StockMovement(models.Model):
    """Immutable audit trail for all stock operations (FR-036, NFR-009, D-030)."""

    class MovementType(models.TextChoices):
        MANUAL_ADJUSTMENT = "manual_adjustment", "Manual adjustment"
        RESERVE = "reserve", "Quote reservation"
        RELEASE = "release", "Quote reservation release"
        DEDUCT = "deduct", "Payment verified deduction"

    inventory_item = models.ForeignKey(
        InventoryItem,
        on_delete=models.CASCADE,
        related_name="movements",
    )
    movement_type = models.CharField(max_length=32, choices=MovementType.choices)
    quantity_delta = models.IntegerField(
        help_text="Signed change in on-hand or reserved quantity depending on movement type.",
    )
    reason = models.CharField(max_length=255)
    order_reference = models.CharField(max_length=64, blank=True, db_index=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="stock_movements",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.inventory_item.product.name} [{self.movement_type}: {self.quantity_delta:+d}]"
