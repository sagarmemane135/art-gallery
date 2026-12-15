import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.accounts.services import ensure_profile
from apps.catalog.models import Product
from apps.catalog.services import published_products_queryset

from .services import (
    get_customer_wishlist_products,
    merge_guest_wishlist,
    toggle_wishlist_item,
)


def wishlist_detail_view(request: HttpRequest) -> HttpResponse:
    """Render wishlist for both guests (browser-local) and authenticated customers (DB)."""
    if request.user.is_authenticated:
        profile = ensure_profile(request.user)
        products = get_customer_wishlist_products(profile)
        return render(
            request,
            "wishlist/wishlist_detail.html",
            {"products": products, "is_guest": False},
        )
    return render(
        request,
        "wishlist/wishlist_detail.html",
        {"products": [], "is_guest": True},
    )


def guest_wishlist_items_view(request: HttpRequest) -> HttpResponse:
    """Return HTML cards for valid published product IDs stored in a guest's localStorage."""
    raw_ids = request.GET.get("ids", "")
    parsed_ids: list[int] = []
    for part in raw_ids.split(","):
        part = part.strip()
        if part.isdigit():
            parsed_ids.append(int(part))
    parsed_ids = parsed_ids[:50]

    products = (
        published_products_queryset().filter(pk__in=parsed_ids)
        if parsed_ids
        else published_products_queryset().none()
    )
    return render(
        request,
        "wishlist/partials/guest_items.html",
        {"products": products},
    )


@login_required
@require_POST
def wishlist_toggle_view(request: HttpRequest, product_id: int) -> HttpResponse:
    profile = ensure_profile(request.user)
    product = get_object_or_404(published_products_queryset(), pk=product_id)
    saved = toggle_wishlist_item(profile=profile, product=product)

    if request.headers.get("HX-Request") == "true":
        return render(
            request,
            "wishlist/partials/wishlist_button.html",
            {"product": product, "in_wishlist": saved},
        )

    if saved:
        messages.success(request, f"Saved '{product.name}' to your wishlist.")
    else:
        messages.info(request, f"Removed '{product.name}' from your wishlist.")
    next_url = request.POST.get("next")
    if next_url:
        return redirect(next_url)
    return redirect("wishlist:detail")


@login_required
@require_POST
def wishlist_merge_view(request: HttpRequest) -> JsonResponse:
    """Merge browser-local guest wishlist IDs into authenticated account wishlist (D-031)."""
    profile = ensure_profile(request.user)
    raw_ids: list[int] = []
    if request.content_type == "application/json":
        try:
            payload = json.loads(request.body.decode("utf-8") or "{}")
            candidates = payload.get("product_ids", [])
            if isinstance(candidates, list):
                raw_ids = [int(x) for x in candidates if str(x).isdigit()]
        except (ValueError, TypeError, json.JSONDecodeError):
            raw_ids = []
    else:
        for val in request.POST.get("product_ids", "").split(","):
            val = val.strip()
            if val.isdigit():
                raw_ids.append(int(val))

    merged_count = merge_guest_wishlist(profile=profile, product_ids=raw_ids)
    return JsonResponse({"merged": merged_count})
