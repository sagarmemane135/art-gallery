"""Domain services for authenticated and guest-merged wishlists (FR-020, FR-021, D-031)."""
from django.db import transaction

from apps.accounts.models import CustomerProfile
from apps.catalog.models import Product
from apps.catalog.services import published_products_queryset

from .models import WishlistItem


def get_customer_wishlist_products(profile: CustomerProfile):
    product_ids = list(
        WishlistItem.objects.filter(customer=profile).values_list("product_id", flat=True)
    )
    if not product_ids:
        return published_products_queryset().none()
    return published_products_queryset().filter(pk__in=product_ids)


@transaction.atomic
def toggle_wishlist_item(*, profile: CustomerProfile, product: Product) -> bool:
    """Toggle product in customer's wishlist. Returns True if now saved, False if removed."""
    existing = WishlistItem.objects.filter(customer=profile, product=product).first()
    if existing is not None:
        existing.delete()
        return False
    if not product.is_published:
        return False
    WishlistItem.objects.create(customer=profile, product=product)
    return True


@transaction.atomic
def merge_guest_wishlist(*, profile: CustomerProfile, product_ids: list[int]) -> int:
    """Merge valid published product IDs from a guest local wishlist into the customer's account."""
    clean_ids = [pid for pid in set(product_ids) if isinstance(pid, int) and pid > 0][:50]
    if not clean_ids:
        return 0
    valid_products = list(published_products_queryset().filter(pk__in=clean_ids))
    existing_ids = set(
        WishlistItem.objects.filter(customer=profile, product_id__in=clean_ids).values_list(
            "product_id", flat=True
        )
    )
    to_create = [
        WishlistItem(customer=profile, product=product)
        for product in valid_products
        if product.pk not in existing_ids
    ]
    if to_create:
        WishlistItem.objects.bulk_create(to_create, ignore_conflicts=True)
    return len(to_create)
