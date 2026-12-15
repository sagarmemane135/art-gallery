import mimetypes

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.http import FileResponse, Http404, HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.accounts.services import ensure_profile
from apps.catalog.models import ProductOption
from apps.catalog.services import published_products_queryset

from .forms import CustomisationRequestForm
from .models import CustomisationRequest, OrderPrepItem
from .services import (
    add_to_order_prep,
    get_order_prep_summary,
    remove_order_prep_item,
    submit_customisation_request,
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


@login_required
def customisation_list_view(request: HttpRequest) -> HttpResponse:
    """List the authenticated customer's own customisation requests."""
    profile = ensure_profile(request.user)
    requests_qs = CustomisationRequest.objects.filter(customer=profile).select_related(
        "product", "option"
    )
    return render(
        request,
        "orders/customisation_list.html",
        {"customisations": requests_qs},
    )


@login_required
def customisation_create_view(request: HttpRequest, slug: str) -> HttpResponse:
    """Allow an authenticated customer to submit a customisation request for a customisable artwork."""
    product = get_object_or_404(published_products_queryset(), slug=slug)
    if not product.is_customisable:
        messages.error(request, "Customisation requests are not available for this artwork.")
        return redirect("catalog:product_detail", slug=product.slug)

    profile = ensure_profile(request.user)
    if request.method == "POST":
        form = CustomisationRequestForm(request.POST, request.FILES, product=product)
        if form.is_valid():
            try:
                created = submit_customisation_request(
                    profile=profile,
                    product=product,
                    option=form.cleaned_data.get("option"),
                    description=form.cleaned_data["description"],
                    reference_image=form.cleaned_data.get("reference_image"),
                )
            except ValidationError as exc:
                form.add_error(None, exc.messages[0])
            else:
                messages.success(
                    request,
                    "Customisation request submitted. The creator will review it before confirming feasibility and pricing.",
                )
                return redirect("orders:customisation_detail", request_id=created.pk)
    else:
        form = CustomisationRequestForm(product=product)

    return render(
        request,
        "orders/customisation_form.html",
        {"form": form, "product": product},
    )


@login_required
def customisation_detail_view(request: HttpRequest, request_id: int) -> HttpResponse:
    """View a single customisation request (strictly owner-scoped)."""
    profile = ensure_profile(request.user)
    customisation = get_object_or_404(
        CustomisationRequest.objects.select_related("product", "option"),
        pk=request_id,
        customer=profile,
    )
    return render(
        request,
        "orders/customisation_detail.html",
        {"customisation": customisation},
    )


@login_required
def customisation_attachment_view(request: HttpRequest, request_id: int) -> HttpResponse:
    """Serve customisation reference image strictly to the request owner or staff creator (D-032)."""
    qs = CustomisationRequest.objects.select_related("customer__user")
    if request.user.is_staff:
        customisation = get_object_or_404(qs, pk=request_id)
    else:
        profile = ensure_profile(request.user)
        customisation = get_object_or_404(qs, pk=request_id, customer=profile)

    if not customisation.reference_image:
        raise Http404("No reference image attached.")

    content_type, _ = mimetypes.guess_type(customisation.reference_image.name)
    return FileResponse(
        customisation.reference_image.open("rb"),
        content_type=content_type or "application/octet-stream",
    )
