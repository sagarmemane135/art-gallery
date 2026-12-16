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
from apps.payments.forms import PaymentSubmissionForm
from apps.payments.services import get_active_payment_instructions
from apps.store_settings.models import StoreProfileSettings, TaxInvoiceSettings

from .forms import (
    CustomisationClarificationReplyForm,
    CustomisationRequestForm,
    OrderSubmissionForm,
)
from .models import CustomisationMessage, CustomisationRequest, Order, OrderPrepItem, OrderQuote
from .services import (
    add_to_order_prep,
    approve_order_quote,
    expire_quote_if_needed,
    get_order_prep_summary,
    reject_order_quote,
    remove_order_prep_item,
    reply_to_customisation_clarification,
    submit_customisation_request,
    submit_order_request,
    update_order_prep_quantity,
)


@login_required
def order_prep_list_view(request: HttpRequest) -> HttpResponse:
    """Display the authenticated customer's order preparation bag and submission form."""
    profile = ensure_profile(request.user)
    items, estimated_subtotal = get_order_prep_summary(profile)
    submission_form = OrderSubmissionForm(profile=profile)
    has_addresses = submission_form.fields["address"].queryset.exists()
    return render(
        request,
        "orders/prep_list.html",
        {
            "items": items,
            "estimated_subtotal": estimated_subtotal,
            "submission_form": submission_form,
            "has_addresses": has_addresses,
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
    requests_qs = (
        CustomisationRequest.objects.filter(customer=profile)
        .select_related("product", "option")
        .prefetch_related("product__images")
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
    """View a single customisation request, Q&A thread, and clarification reply form (owner-scoped)."""
    profile = ensure_profile(request.user)
    customisation = get_object_or_404(
        CustomisationRequest.objects.select_related("product", "option").prefetch_related("messages"),
        pk=request_id,
        customer=profile,
    )
    reply_form = (
        CustomisationClarificationReplyForm()
        if customisation.status == CustomisationRequest.Status.NEEDS_CLARIFICATION
        else None
    )
    store_cfg = StoreProfileSettings.get_solo()
    customisation_whatsapp_url = store_cfg.whatsapp_support_url(
        custom_message=(
            f"Hello! Regarding customisation request #{customisation.pk} "
            f"for '{customisation.product.name}'."
        )
    )
    return render(
        request,
        "orders/customisation_detail.html",
        {
            "customisation": customisation,
            "thread_messages": list(customisation.messages.all()),
            "reply_form": reply_form,
            "customisation_whatsapp_url": customisation_whatsapp_url,
            "whatsapp_fab_url": customisation_whatsapp_url,
        },
    )


@login_required
@require_POST
def customisation_reply_view(request: HttpRequest, request_id: int) -> HttpResponse:
    """Allow customer to reply when creator requests clarification (D-038)."""
    profile = ensure_profile(request.user)
    customisation = get_object_or_404(CustomisationRequest, pk=request_id, customer=profile)
    form = CustomisationClarificationReplyForm(request.POST, request.FILES)
    if not form.is_valid():
        first_err = next(iter(form.errors.values()))[0]
        messages.error(request, first_err)
        return redirect("orders:customisation_detail", request_id=customisation.pk)

    try:
        reply_to_customisation_clarification(
            profile=profile,
            customisation=customisation,
            message=form.cleaned_data["message"],
            reference_image=form.cleaned_data.get("reference_image"),
        )
    except ValidationError as exc:
        messages.error(request, exc.messages[0])
    else:
        messages.success(
            request,
            "Your clarification reply has been sent to the creator for review.",
        )
    return redirect("orders:customisation_detail", request_id=customisation.pk)


@login_required
def customisation_message_attachment_view(
    request: HttpRequest, request_id: int, message_id: int
) -> HttpResponse:
    """Serve a clarification reply attachment strictly to owner or staff creator."""
    qs = CustomisationMessage.objects.select_related("customisation__customer__user")
    if request.user.is_staff:
        msg = get_object_or_404(qs, pk=message_id, customisation_id=request_id)
    else:
        profile = ensure_profile(request.user)
        msg = get_object_or_404(
            qs,
            pk=message_id,
            customisation_id=request_id,
            customisation__customer=profile,
        )

    if not msg.reference_image:
        raise Http404("No attachment on this message.")

    content_type, _ = mimetypes.guess_type(msg.reference_image.name)
    return FileResponse(
        msg.reference_image.open("rb"),
        content_type=content_type or "application/octet-stream",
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


@login_required
@require_POST
def order_submit_view(request: HttpRequest) -> HttpResponse:
    """Submit the customer's prepared bag as a formal order request awaiting creator quote."""
    profile = ensure_profile(request.user)
    form = OrderSubmissionForm(request.POST, profile=profile)
    if not form.is_valid():
        messages.error(request, "Please select a valid India delivery address before submitting.")
        return redirect("orders:prep_list")

    customisation_ids = []
    if "customisations" in form.cleaned_data and form.cleaned_data["customisations"]:
        customisation_ids = [c.pk for c in form.cleaned_data["customisations"]]

    try:
        order = submit_order_request(
            profile=profile,
            address=form.cleaned_data["address"],
            customer_note=form.cleaned_data.get("customer_note", ""),
            customisation_ids=customisation_ids,
        )
    except ValidationError as exc:
        messages.error(request, exc.messages[0])
        return redirect("orders:prep_list")

    messages.success(
        request,
        f"Order request {order.order_reference} submitted! The creator will review it and send your final quote including shipping.",
    )
    return redirect("orders:order_detail", order_reference=order.order_reference)


@login_required
def order_list_view(request: HttpRequest) -> HttpResponse:
    """Display the authenticated customer's own order history."""
    profile = ensure_profile(request.user)
    orders = list(
        Order.objects.filter(customer=profile).prefetch_related(
            "items",
            "items__product__images",
            "quotes",
        )
    )
    return render(request, "orders/order_list.html", {"orders": orders})


@login_required
def order_detail_view(request: HttpRequest, order_reference: str) -> HttpResponse:
    """Display order details, active quote breakdown, quote history, and status timeline (owner-scoped)."""
    profile = ensure_profile(request.user)
    order = get_object_or_404(
        Order.objects.select_related("shipment").prefetch_related(
            "items",
            "quotes",
            "status_history",
            "customisation_requests",
            "payment_submissions",
        ),
        order_reference=order_reference,
        customer=profile,
    )
    active_quote = order.active_quote
    if active_quote and expire_quote_if_needed(active_quote):
        order.refresh_from_db()
        active_quote = order.active_quote

    payment_methods = []
    payment_form = None
    if order.status == Order.Status.AWAITING_PAYMENT:
        for instr in get_active_payment_instructions():
            payment_methods.append(
                {
                    "instruction": instr,
                    "upi_uri": instr.build_upi_intent_uri(
                        amount=order.grand_total,
                        order_reference=order.order_reference,
                    ),
                }
            )
        payment_form = PaymentSubmissionForm()

    store_cfg = StoreProfileSettings.get_solo()
    order_whatsapp_url = store_cfg.whatsapp_support_url(
        custom_message=f"Hello! I need help with order {order.order_reference}."
    )

    return render(
        request,
        "orders/order_detail.html",
        {
            "order": order,
            "active_quote": active_quote,
            "quotes": list(order.quotes.all()),
            "status_history": list(order.status_history.all()),
            "payment_methods": payment_methods,
            "payment_form": payment_form,
            "payment_submissions": list(order.payment_submissions.all()),
            "shipment": getattr(order, "shipment", None),
            "order_whatsapp_url": order_whatsapp_url,
            "whatsapp_fab_url": order_whatsapp_url,
        },
    )


@login_required
@require_POST
def quote_approve_view(request: HttpRequest, order_reference: str, quote_id: int) -> HttpResponse:
    profile = ensure_profile(request.user)
    order = get_object_or_404(Order, order_reference=order_reference, customer=profile)
    get_object_or_404(OrderQuote, pk=quote_id, order=order)
    try:
        quote = approve_order_quote(profile=profile, order=order, quote_id=quote_id)
    except ValidationError as exc:
        messages.error(request, exc.messages[0])
    else:
        messages.success(
            request,
            f"Quote v{quote.version} (INR {quote.total}) approved. Please follow the payment instructions below and submit your reference for manual creator verification.",
        )
    return redirect("orders:order_detail", order_reference=order.order_reference)


@login_required
@require_POST
def quote_reject_view(request: HttpRequest, order_reference: str, quote_id: int) -> HttpResponse:
    profile = ensure_profile(request.user)
    order = get_object_or_404(Order, order_reference=order_reference, customer=profile)
    get_object_or_404(OrderQuote, pk=quote_id, order=order)
    try:
        quote = reject_order_quote(profile=profile, order=order, quote_id=quote_id)
    except ValidationError as exc:
        messages.error(request, exc.messages[0])
    else:
        messages.info(
            request,
            f"Quote v{quote.version} rejected and reserved stock has been released.",
        )
    return redirect("orders:order_detail", order_reference=order.order_reference)


@login_required
def order_invoice_view(request: HttpRequest, order_reference: str) -> HttpResponse:
    """Printable Order Receipt (non-GST default) or Tax Invoice (when configured), owner/staff only."""
    qs = Order.objects.prefetch_related("items", "quotes")
    if request.user.is_staff:
        order = get_object_or_404(qs, order_reference=order_reference)
    else:
        profile = ensure_profile(request.user)
        order = get_object_or_404(qs, order_reference=order_reference, customer=profile)

    verified_statuses = {
        Order.Status.PAYMENT_VERIFIED,
        Order.Status.PROCESSING,
        Order.Status.SHIPPED,
        Order.Status.DELIVERED,
        Order.Status.CLOSED,
    }
    if order.status not in verified_statuses:
        raise Http404("Receipt/invoice is available only after payment has been verified.")

    tax_cfg = TaxInvoiceSettings.get_solo()
    is_tax_invoice = order.tax_amount > 0 or order.tax_rate_percent_snapshot > 0
    document_title = (
        tax_cfg.document_title_gst if is_tax_invoice else tax_cfg.document_title_non_gst
    )

    return render(
        request,
        "orders/order_invoice.html",
        {
            "order": order,
            "tax_cfg": tax_cfg,
            "is_tax_invoice": is_tax_invoice,
            "document_title": document_title,
        },
    )
