from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.accounts.services import ensure_profile
from apps.catalog.models import Product, ProductOption
from apps.catalog.services import published_products_queryset

from .models import OrderPrepItem
from .services import (
    add_to_order_prep,
    get_order_prep_summary,
    remove_order_prep_item,
    update_order_prep_quantity,
)


@login_required
def order_prep_list_view(request: HttpRequest) -> HttpResponse:
    """Display the authenticated customer's order preparation bag."""
    profile = ensure_profile(request.user)
    items, estimated_subtotal = get_order_prep_summary(profile)
    return render(
        request,
        "orders/prep_list.html",
        {
            "items": items,
            "estimated_subtotal": estimated_subtotal,
        },
    )


@login_required
@require_POST
def order_prep_add_view(request: HttpRequest) -> HttpResponse:
    """Add a published artwork (with optional frame/add-on) to the customer's order preparation bag."""
    profile = ensure_profile(request.user)
    product_id = request.POST.get("product_id", "")
    if not str(product_id).isdigit():
        messages.error(request, "Invalid artwork selection.")
        return redirect("catalog:gallery_list")

    product = get_object_or_404(published_products_queryset(), pk=int(product_id))

    option = None
    option_id = request.POST.get("option_id", "").strip()
    if option_id:
        if not option_id.isdigit():
            messages.error(request, "Invalid option selection.")
            return redirect("catalog:product_detail", slug=product.slug)
        option = get_object_or_404(ProductOption, pk=int(option_id), product=product, is_active=True)

    raw_qty = request.POST.get("quantity", "1").strip()
    try:
        quantity = int(raw_qty)
    except ValueError:
        messages.error(request, "Please enter a valid quantity.")
        return redirect("catalog:product_detail", slug=product.slug)

    try:
        add_to_order_prep(profile=profile, product=product, option=option, quantity=quantity)
    except ValidationError as exc:
        messages.error(request, exc.messages[0])
        return redirect("catalog:product_detail", slug=product.slug)

    messages.success(request, f"Added '{product.name}' to your order request preparation.")
    return redirect("orders:prep_list")


@login_required
@require_POST
def order_prep_update_view(request: HttpRequest, item_id: int) -> HttpResponse:
    profile = ensure_profile(request.user)
    get_object_or_404(OrderPrepItem, pk=item_id, customer=profile)
    raw_qty = request.POST.get("quantity", "").strip()
    try:
        quantity = int(raw_qty)
        update_order_prep_quantity(profile=profile, item_id=item_id, quantity=quantity)
        messages.success(request, "Quantity updated.")
    except ValueError:
        messages.error(request, "Please enter a valid quantity.")
    except ValidationError as exc:
        messages.error(request, exc.messages[0])
    return redirect("orders:prep_list")


@login_required
@require_POST
def order_prep_remove_view(request: HttpRequest, item_id: int) -> HttpResponse:
    profile = ensure_profile(request.user)
    get_object_or_404(OrderPrepItem, pk=item_id, customer=profile)
    remove_order_prep_item(profile=profile, item_id=item_id)
    messages.info(request, "Removed item from your order request preparation.")
    return redirect("orders:prep_list")
