from django.db import models

from apps.accounts.models import CustomerProfile
from apps.catalog.models import Product


class WishlistItem(models.Model):
    """Authenticated customer wishlist item (FR-021). Never reserves stock."""

    customer = models.ForeignKey(
        CustomerProfile,
        on_delete=models.CASCADE,
        related_name="wishlist_items",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="wishlisted_by",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["customer", "product"],
                name="uniq_customer_wishlist_product",
            )
        ]

    def __str__(self) -> str:
        return f"{self.customer} -> {self.product.name}"
