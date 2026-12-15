from decimal import Decimal

from django.db import models

from apps.accounts.models import CustomerProfile
from apps.catalog.models import Product, ProductOption
from apps.catalog.services import calculate_effective_price


class OrderPrepItem(models.Model):
    """Authenticated customer's prepared item prior to submitting an order request (FR-022, FR-023).

    Does not reserve stock (stock is reserved when creator issues a quote per D-030).
    """

    customer = models.ForeignKey(
        CustomerProfile,
        on_delete=models.CASCADE,
        related_name="order_prep_items",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="order_prep_items",
    )
    option = models.ForeignKey(
        ProductOption,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="order_prep_items",
    )
    quantity = models.PositiveIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    @property
    def unit_price(self) -> Decimal:
        return calculate_effective_price(self.product, self.option)

    @property
    def line_total(self) -> Decimal:
        return self.unit_price * self.quantity

    def __str__(self) -> str:
        opt = f" ({self.option.value})" if self.option else ""
        return f"{self.customer}: {self.product.name}{opt} x{self.quantity}"
