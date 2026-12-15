from decimal import Decimal

from django.conf import settings
from django.db import models

from apps.accounts.models import CustomerProfile
from apps.catalog.media_utils import customisation_image_upload_to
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


class CustomisationRequest(models.Model):
    """Customer customisation request reviewed by creator before pricing (FR-040 to FR-043, D-032)."""

    class Status(models.TextChoices):
        SUBMITTED = "submitted", "Submitted (awaiting creator review)"
        NEEDS_CLARIFICATION = "needs_clarification", "Needs clarification"
        ACCEPTED = "accepted", "Accepted"
        DECLINED = "declined", "Declined"

    customer = models.ForeignKey(
        CustomerProfile,
        on_delete=models.CASCADE,
        related_name="customisation_requests",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="customisation_requests",
    )
    option = models.ForeignKey(
        ProductOption,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="customisation_requests",
    )
    description = models.TextField(
        help_text="Customer's customisation instructions (subject to creator review).",
    )
    reference_image = models.ImageField(
        upload_to=customisation_image_upload_to,
        blank=True,
        null=True,
    )
    status = models.CharField(
        max_length=32,
        choices=Status.choices,
        default=Status.SUBMITTED,
        db_index=True,
    )
    creator_response = models.TextField(
        blank=True,
        help_text="Creator's response, feasibility notes, or clarification questions.",
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_customisations",
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Customisation #{self.pk} — {self.product.name} ({self.get_status_display()})"
