from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models, transaction
from django.utils.text import slugify

from .media_utils import product_image_upload_to


class Category(models.Model):
    """Artwork category managed by the creator (FR-031)."""

    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True, blank=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    display_order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["display_order", "name"]
        verbose_name_plural = "Categories"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return self.name


class Product(models.Model):
    """Artwork listing with base price and controlled publication lifecycle (FR-030, FR-031, D-029)."""

    class PublicationStatus(models.TextChoices):
        DRAFT = "draft", "Draft"
        PUBLISHED = "published", "Published"
        UNPUBLISHED = "unpublished", "Unpublished"
        ARCHIVED = "archived", "Archived"

    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="products",
    )
    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    description = models.TextField()
    base_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
        help_text="Base artwork price in INR (excluding optional add-ons and shipping).",
    )
    publication_status = models.CharField(
        max_length=20,
        choices=PublicationStatus.choices,
        default=PublicationStatus.DRAFT,
        db_index=True,
    )
    is_customisable = models.BooleanField(
        default=True,
        help_text="Whether customers may attach a customisation request to this artwork.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name) or "artwork"
            candidate = base_slug
            counter = 1
            while Product.objects.exclude(pk=self.pk).filter(slug=candidate).exists():
                counter += 1
                candidate = f"{base_slug}-{counter}"
            self.slug = candidate
        super().save(*args, **kwargs)

    @property
    def is_published(self) -> bool:
        return (
            self.publication_status == self.PublicationStatus.PUBLISHED
            and self.category.is_active
        )

    def __str__(self) -> str:
        return self.name


class ProductOption(models.Model):
    """Optional creator-defined adjustment (e.g., custom frame) priced on top of base_price (FR-034, D-029)."""

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="options",
    )
    label = models.CharField(
        max_length=80,
        default="Frame",
        help_text="Option group name, e.g., Frame or Finish.",
    )
    value = models.CharField(
        max_length=120,
        help_text="Option choice, e.g., Natural Teak Frame.",
    )
    price_adjustment = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
        help_text="Additional amount in INR added on top of the product base price.",
    )
    sku = models.CharField(max_length=64, blank=True)
    is_active = models.BooleanField(default=True)
    display_order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["display_order", "label", "value"]
        constraints = [
            models.UniqueConstraint(
                fields=["product", "label", "value"],
                name="uniq_product_option_label_value",
            )
        ]

    @property
    def effective_price(self) -> Decimal:
        return self.product.base_price + self.price_adjustment

    def __str__(self) -> str:
        return f"{self.label}: {self.value} (+INR {self.price_adjustment})"


class CatalogPriceAuditLog(models.Model):
    """Audit trail for administrative price changes (NFR-009)."""

    class FieldChanged(models.TextChoices):
        BASE_PRICE = "base_price", "Product base price"
        PRICE_ADJUSTMENT = "price_adjustment", "Option price adjustment"

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="price_audit_logs",
    )
    option = models.ForeignKey(
        ProductOption,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="price_audit_logs",
    )
    field_changed = models.CharField(max_length=32, choices=FieldChanged.choices)
    old_value = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    new_value = models.DecimalField(max_digits=10, decimal_places=2)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="catalog_price_changes",
    )
    changed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-changed_at"]

    def __str__(self) -> str:
        return f"{self.product.name} ({self.field_changed}: {self.old_value} -> {self.new_value})"


class ProductImage(models.Model):
    """Validated artwork image stored locally in MEDIA_ROOT (FR-032, FR-033, D-022, D-026)."""

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="images",
    )
    image = models.ImageField(upload_to=product_image_upload_to)
    alt_text = models.CharField(
        max_length=200,
        blank=True,
        help_text="Accessible description of the artwork photo.",
    )
    display_order = models.PositiveIntegerField(default=0)
    is_primary = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-is_primary", "display_order", "id"]

    @transaction.atomic
    def save(self, *args, **kwargs):
        existing_others = ProductImage.objects.filter(product=self.product)
        if self.pk:
            existing_others = existing_others.exclude(pk=self.pk)
        if not existing_others.exists():
            self.is_primary = True
        elif self.is_primary:
            existing_others.filter(is_primary=True).update(is_primary=False)
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"Image for {self.product.name} (#{self.pk})"
