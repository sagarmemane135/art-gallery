from django.core.paginator import Paginator
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, render

from apps.accounts.services import ensure_profile
from apps.store_settings.models import StoreProfileSettings
from apps.wishlist.models import WishlistItem

from .models import Category
from .services import active_categories_queryset, published_products_queryset


def gallery_list_view(request: HttpRequest, category_slug: str | None = None) -> HttpResponse:
    """Public catalogue with category filtering, search, sorting, pagination, and HTMX partial support."""
    categories = active_categories_queryset()
    active_category = None
    if category_slug:
        active_category = get_object_or_404(Category, slug=category_slug, is_active=True)

    query = request.GET.get("q", "").strip()
    sort = request.GET.get("sort", "newest").strip()
    if sort not in {"newest", "price_asc", "price_desc"}:
        sort = "newest"

    products_qs = published_products_queryset(
        category=active_category,
        query=query,
        sort=sort,
    )
    paginator = Paginator(products_qs, 12)
    page_obj = paginator.get_page(request.GET.get("page"))

    context = {
        "categories": categories,
        "active_category": active_category,
        "page_obj": page_obj,
        "products": page_obj.object_list,
        "query": query,
        "sort": sort,
    }
    if request.headers.get("HX-Request") == "true":
        return render(request, "catalog/partials/product_grid.html", context)
    return render(request, "catalog/gallery_list.html", context)


def product_detail_view(request: HttpRequest, slug: str) -> HttpResponse:
    """Public detail page for a published artwork."""
    product = get_object_or_404(published_products_queryset(), slug=slug)
    images = list(product.images.all())
    options = list(product.options.all())

    sellable_quantity = 0
    if hasattr(product, "inventory") and product.inventory is not None:
        sellable_quantity = product.inventory.sellable_quantity

    in_wishlist = False
    if request.user.is_authenticated:
        profile = ensure_profile(request.user)
        in_wishlist = WishlistItem.objects.filter(customer=profile, product=product).exists()

    store_cfg = StoreProfileSettings.get_solo()
    product_url = request.build_absolute_uri(request.path)
    product_whatsapp_url = store_cfg.whatsapp_support_url(
        custom_message=(
            f"Hi! I'm interested in '{product.name}' (INR {product.base_price}) — {product_url}"
        )
    )

    return render(
        request,
        "catalog/product_detail.html",
        {
            "product": product,
            "images": images,
            "options": options,
            "sellable_quantity": sellable_quantity,
            "in_wishlist": in_wishlist,
            "whatsapp_fab_url": product_whatsapp_url,
        },
    )
