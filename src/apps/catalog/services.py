"""Domain services for catalogue pricing, publication transitions, and price audit logging."""
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Prefetch, Q, QuerySet

from .models import CatalogPriceAuditLog, Category, Product, ProductImage, ProductOption


def calculate_effective_price(product: Product, option: ProductOption | None = None) -> Decimal:
    """Compute server-side effective unit price (base_price + optional adjustment)."""
    if product.base_price < Decimal("0.00"):
        raise ValidationError("Product base price cannot be negative.")
    if option is None:
        return product.base_price
    if option.product_id != product.pk:
        raise ValidationError("Selected option does not belong to this product.")
    if not option.is_active:
        raise ValidationError("Selected option is not active.")
    if option.price_adjustment < Decimal("0.00"):
        raise ValidationError("Option price adjustment cannot be negative.")
    return product.base_price + option.price_adjustment


def record_product_price_change(
    *,
    product: Product,
    old_price: Decimal | None,
    new_price: Decimal,
    changed_by=None,
) -> CatalogPriceAuditLog | None:
    if old_price == new_price:
        return None
    return CatalogPriceAuditLog.objects.create(
        product=product,
        field_changed=CatalogPriceAuditLog.FieldChanged.BASE_PRICE,
        old_value=old_price,
        new_value=new_price,
        changed_by=changed_by,
    )


def record_option_price_change(
    *,
    option: ProductOption,
    old_adjustment: Decimal | None,
    new_adjustment: Decimal,
    changed_by=None,
) -> CatalogPriceAuditLog | None:
    if old_adjustment == new_adjustment:
        return None
    return CatalogPriceAuditLog.objects.create(
        product=option.product,
        option=option,
        field_changed=CatalogPriceAuditLog.FieldChanged.PRICE_ADJUSTMENT,
        old_value=old_adjustment,
        new_value=new_adjustment,
        changed_by=changed_by,
    )


@transaction.atomic
def update_product_base_price(*, product: Product, new_price: Decimal, changed_by=None) -> Product:
    if new_price < Decimal("0.00"):
        raise ValidationError("Product base price cannot be negative.")
    old_price = product.base_price
    product.base_price = new_price
    product.full_clean()
    product.save(update_fields=["base_price", "updated_at"])
    record_product_price_change(
        product=product,
        old_price=old_price,
        new_price=new_price,
        changed_by=changed_by,
    )
    return product


@transaction.atomic
def publish_product(product: Product) -> Product:
    if not product.category.is_active:
        raise ValidationError("Cannot publish a product in an inactive category.")
    if product.base_price < Decimal("0.00"):
        raise ValidationError("Cannot publish a product with a negative base price.")
    product.publication_status = Product.PublicationStatus.PUBLISHED
    product.save(update_fields=["publication_status", "updated_at"])
    return product


@transaction.atomic
def unpublish_product(product: Product) -> Product:
    product.publication_status = Product.PublicationStatus.UNPUBLISHED
    product.save(update_fields=["publication_status", "updated_at"])
    return product


@transaction.atomic
def archive_product(product: Product) -> Product:
    product.publication_status = Product.PublicationStatus.ARCHIVED
    product.save(update_fields=["publication_status", "updated_at"])
    return product


def active_categories_queryset() -> QuerySet[Category]:
    """Return active categories ordered for storefront navigation."""
    return Category.objects.filter(is_active=True).order_by("display_order", "name")


def published_products_queryset(
    *,
    category: Category | None = None,
    query: str = "",
    sort: str = "newest",
) -> QuerySet[Product]:
    """Return published products in active categories with prefetched images, options, and stock."""
    qs = (
        Product.objects.filter(
            publication_status=Product.PublicationStatus.PUBLISHED,
            category__is_active=True,
        )
        .select_related("category", "inventory")
        .prefetch_related(
            Prefetch("images", queryset=ProductImage.objects.order_by("-is_primary", "display_order", "id")),
            Prefetch(
                "options",
                queryset=ProductOption.objects.filter(is_active=True).order_by(
                    "display_order", "label", "value"
                ),
            ),
        )
    )
    if category is not None:
        qs = qs.filter(category=category)

    cleaned_query = (query or "").strip()
    if cleaned_query:
        qs = qs.filter(
            Q(name__icontains=cleaned_query)
            | Q(description__icontains=cleaned_query)
            | Q(category__name__icontains=cleaned_query)
        )

    if sort == "price_asc":
        qs = qs.order_by("base_price", "-created_at")
    elif sort == "price_desc":
        qs = qs.order_by("-base_price", "-created_at")
    else:
        qs = qs.order_by("-created_at")

    return qs
