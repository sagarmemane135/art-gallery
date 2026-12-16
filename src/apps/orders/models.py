from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone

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
    order = models.ForeignKey(
        "Order",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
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


class CustomisationMessage(models.Model):
    """Q&A clarification message thread on a CustomisationRequest (FR-042, D-038)."""

    class SenderRole(models.TextChoices):
        CUSTOMER = "customer", "Customer"
        CREATOR = "creator", "Creator"

    customisation = models.ForeignKey(
        CustomisationRequest,
        on_delete=models.CASCADE,
        related_name="messages",
    )
    sender_role = models.CharField(max_length=16, choices=SenderRole.choices)
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="customisation_messages",
    )
    message = models.TextField()
    reference_image = models.ImageField(
        upload_to=customisation_image_upload_to,
        blank=True,
        null=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]

    def __str__(self) -> str:
        return f"Customisation #{self.customisation_id} ({self.get_sender_role_display()})"


class Order(models.Model):
    """Customer order request and lifecycle record with immutable address/total snapshots (FR-050 to FR-059)."""

    class Status(models.TextChoices):
        SUBMITTED_PENDING_REVIEW = "submitted_pending_review", "Submitted — awaiting creator quote"
        AWAITING_CUSTOMER_QUOTE_DECISION = (
            "awaiting_customer_quote_decision",
            "Final quote ready — awaiting your decision",
        )
        QUOTE_REJECTED = "quote_rejected", "Quote rejected"
        AWAITING_PAYMENT = "awaiting_payment", "Quote approved — awaiting payment"
        PAYMENT_UNDER_REVIEW = "payment_under_review", "Payment under creator review"
        PAYMENT_VERIFIED = "payment_verified", "Payment verified"
        PROCESSING = "processing", "Processing"
        SHIPPED = "shipped", "Shipped"
        DELIVERED = "delivered", "Delivered"
        CLOSED = "closed", "Closed"

    customer = models.ForeignKey(
        CustomerProfile,
        on_delete=models.PROTECT,
        related_name="orders",
    )
    order_reference = models.CharField(max_length=32, unique=True, db_index=True)
    status = models.CharField(
        max_length=40,
        choices=Status.choices,
        default=Status.SUBMITTED_PENDING_REVIEW,
        db_index=True,
    )

    # Delivery address snapshot (FR-059)
    shipping_recipient_name = models.CharField(max_length=150)
    shipping_address_line_1 = models.CharField(max_length=255)
    shipping_address_line_2 = models.CharField(max_length=255, blank=True)
    shipping_landmark = models.CharField(max_length=255, blank=True)
    shipping_city = models.CharField(max_length=100)
    shipping_state = models.CharField(max_length=100)
    shipping_postal_code = models.CharField(max_length=6)
    shipping_country = models.CharField(max_length=64, default="India")

    customer_note = models.TextField(blank=True)
    currency = models.CharField(max_length=8, default="INR")

    items_subtotal_snapshot = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    shipping_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    extra_charges_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    tax_label_snapshot = models.CharField(max_length=40, blank=True)
    tax_rate_percent_snapshot = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    tax_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    grand_total = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    invoice_number = models.CharField(max_length=64, blank=True, db_index=True)
    stock_reserved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    @property
    def active_quote(self):
        return self.quotes.filter(is_active=True).order_by("-version").first()

    def __str__(self) -> str:
        return f"{self.order_reference} ({self.get_status_display()})"


class OrderItem(models.Model):
    """Immutable snapshot of a product/option/price line on an order (FR-059)."""

    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="items",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="order_items",
    )
    option = models.ForeignKey(
        ProductOption,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="order_items",
    )
    product_name_snapshot = models.CharField(max_length=200)
    option_snapshot = models.CharField(max_length=220, blank=True)
    unit_price_snapshot = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    quantity = models.PositiveIntegerField(default=1)
    line_total_snapshot = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
    )

    class Meta:
        ordering = ["id"]

    def __str__(self) -> str:
        opt = f" ({self.option_snapshot})" if self.option_snapshot else ""
        return f"{self.product_name_snapshot}{opt} x{self.quantity}"


class OrderQuote(models.Model):
    """Immutable versioned creator final quote including shipping and expiry (FR-052 to FR-058, D-033)."""

    class Decision(models.TextChoices):
        PENDING = "pending", "Pending customer decision"
        APPROVED = "approved", "Approved by customer"
        REJECTED = "rejected", "Rejected by customer"
        EXPIRED = "expired", "Expired"
        SUPERSEDED = "superseded", "Superseded by newer quote"

    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="quotes",
    )
    version = models.PositiveIntegerField()
    items_subtotal = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    shipping_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    extra_charges_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    tax_label_snapshot = models.CharField(max_length=40, blank=True)
    tax_rate_percent_snapshot = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    tax_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    total = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    notes = models.TextField(blank=True)
    expires_at = models.DateTimeField()
    is_active = models.BooleanField(default=True)
    decision = models.CharField(
        max_length=24,
        choices=Decision.choices,
        default=Decision.PENDING,
    )
    decided_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_quotes",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-version"]
        constraints = [
            models.UniqueConstraint(
                fields=["order", "version"],
                name="uniq_order_quote_version",
            )
        ]

    @property
    def is_expired(self) -> bool:
        return self.decision == self.Decision.EXPIRED or (
            self.decision == self.Decision.PENDING and timezone.now() > self.expires_at
        )

    def __str__(self) -> str:
        return f"{self.order.order_reference} — Quote v{self.version} (INR {self.total})"


class OrderStatusHistory(models.Model):
    """Immutable audit log of order status transitions (FR-080, FR-081, NFR-009)."""

    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="status_history",
    )
    old_status = models.CharField(max_length=40, blank=True)
    new_status = models.CharField(max_length=40)
    note = models.CharField(max_length=255, blank=True)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="order_status_changes",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        verbose_name_plural = "Order status histories"

    def __str__(self) -> str:
        return f"{self.order.order_reference}: {self.old_status or 'new'} -> {self.new_status}"


class ShipmentRecord(models.Model):
    """Domestic India fulfilment and shipping tracking details recorded by creator (FR-065)."""

    order = models.OneToOneField(
        Order,
        on_delete=models.CASCADE,
        related_name="shipment",
    )
    carrier_name = models.CharField(max_length=120, blank=True)
    tracking_number = models.CharField(max_length=120, blank=True)
    tracking_url = models.URLField(blank=True)
    dispatched_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="updated_shipments",
    )
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"Shipment for {self.order.order_reference}"
