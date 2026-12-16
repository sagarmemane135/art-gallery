"""Domain services for authenticated order preparation, customisations, orders, and versioned quotes."""
import secrets
from datetime import timedelta
from decimal import ROUND_HALF_UP, Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Max, Sum
from django.utils import timezone

from apps.accounts.models import CustomerAddress, CustomerProfile
from apps.catalog.media_utils import validate_and_sanitize_image
from apps.catalog.models import Product, ProductOption
from apps.catalog.services import calculate_effective_price
from apps.inventory.models import InventoryItem
from apps.inventory.services import release_stock, reserve_stock
from apps.notifications.models import NotificationLog
from apps.notifications.services import notify_order_event
from apps.store_settings.models import TaxInvoiceSettings

from .models import (
    CustomisationMessage,
    CustomisationRequest,
    Order,
    OrderItem,
    OrderPrepItem,
    OrderQuote,
    OrderStatusHistory,
)


def _get_sellable_quantity(product: Product) -> int:
    try:
        return product.inventory.sellable_quantity
    except InventoryItem.DoesNotExist:
        return 0


def _validate_product_and_option(product: Product, option: ProductOption | None) -> None:
    if not product.is_published:
        raise ValidationError("This artwork is not currently available for ordering.")
    # Validates option belongs to product, is active, and has valid pricing
    calculate_effective_price(product, option)


@transaction.atomic
def add_to_order_prep(
    *,
    profile: CustomerProfile,
    product: Product,
    option: ProductOption | None = None,
    quantity: int = 1,
) -> OrderPrepItem:
    """Add or increment a prepared order item after validating availability and stock."""
    if quantity <= 0:
        raise ValidationError("Quantity must be at least 1.")
    _validate_product_and_option(product, option)

    existing = OrderPrepItem.objects.filter(
        customer=profile,
        product=product,
        option=option,
    ).first()

    other_qty_for_product = (
        OrderPrepItem.objects.filter(customer=profile, product=product)
        .exclude(pk=existing.pk if existing else None)
        .aggregate(total=Sum("quantity"))["total"]
        or 0
    )
    new_item_qty = (existing.quantity if existing else 0) + quantity
    total_requested_for_product = other_qty_for_product + new_item_qty

    sellable = _get_sellable_quantity(product)
    if sellable < total_requested_for_product:
        raise ValidationError(
            f"Only {sellable} cop{'y' if sellable == 1 else 'ies'} of '{product.name}' currently available."
        )

    if existing is not None:
        existing.quantity = new_item_qty
        existing.save(update_fields=["quantity", "updated_at"])
        return existing

    return OrderPrepItem.objects.create(
        customer=profile,
        product=product,
        option=option,
        quantity=new_item_qty,
    )


@transaction.atomic
def update_order_prep_quantity(
    *,
    profile: CustomerProfile,
    item_id: int,
    quantity: int,
) -> OrderPrepItem:
    """Update quantity of a customer's own prepared item with server-side stock validation."""
    if quantity <= 0:
        raise ValidationError("Quantity must be at least 1.")
    item = OrderPrepItem.objects.select_related("product", "option").get(
        pk=item_id,
        customer=profile,
    )
    _validate_product_and_option(item.product, item.option)

    other_qty_for_product = (
        OrderPrepItem.objects.filter(customer=profile, product=item.product)
        .exclude(pk=item.pk)
        .aggregate(total=Sum("quantity"))["total"]
        or 0
    )
    sellable = _get_sellable_quantity(item.product)
    if sellable < (other_qty_for_product + quantity):
        raise ValidationError(
            f"Only {sellable} cop{'y' if sellable == 1 else 'ies'} of '{item.product.name}' currently available."
        )

    item.quantity = quantity
    item.save(update_fields=["quantity", "updated_at"])
    return item


@transaction.atomic
def remove_order_prep_item(*, profile: CustomerProfile, item_id: int) -> None:
    item = OrderPrepItem.objects.get(pk=item_id, customer=profile)
    item.delete()


def get_order_prep_summary(profile: CustomerProfile) -> tuple[list[OrderPrepItem], Decimal]:
    """Return a customer's prepared items and server-calculated estimated subtotal (excluding shipping)."""
    items = list(
        OrderPrepItem.objects.filter(customer=profile)
        .select_related("product", "product__category", "product__inventory", "option")
        .prefetch_related("product__images")
    )
    subtotal = sum((item.line_total for item in items), Decimal("0.00"))
    return items, subtotal


@transaction.atomic
def submit_customisation_request(
    *,
    profile: CustomerProfile,
    product: Product,
    description: str,
    option: ProductOption | None = None,
    reference_image=None,
) -> CustomisationRequest:
    """Create a customisation request in `submitted` status after validating product and image."""
    if not product.is_published:
        raise ValidationError("This artwork is not currently available.")
    if not product.is_customisable:
        raise ValidationError("Customisation requests are not enabled for this artwork.")
    if option is not None:
        calculate_effective_price(product, option)

    cleaned_desc = (description or "").strip()
    if len(cleaned_desc) < 10:
        raise ValidationError("Please describe your customisation request (at least 10 characters).")

    sanitized_image = None
    if reference_image is not None:
        sanitized_image = validate_and_sanitize_image(
            reference_image,
            max_bytes=getattr(settings, "CUSTOMISATION_IMAGE_MAX_BYTES", 5 * 1024 * 1024),
            max_width=getattr(settings, "CUSTOMISATION_IMAGE_MAX_WIDTH", 4000),
            max_height=getattr(settings, "CUSTOMISATION_IMAGE_MAX_HEIGHT", 4000),
        )

    return CustomisationRequest.objects.create(
        customer=profile,
        product=product,
        option=option,
        description=cleaned_desc,
        reference_image=sanitized_image,
        status=CustomisationRequest.Status.SUBMITTED,
    )


@transaction.atomic
def review_customisation_request(
    *,
    customisation: CustomisationRequest,
    status: str,
    creator_response: str = "",
    reviewer=None,
) -> CustomisationRequest:
    """Record creator review decision and timestamp on a customisation request."""
    valid_statuses = {choice[0] for choice in CustomisationRequest.Status.choices}
    if status not in valid_statuses:
        raise ValidationError("Invalid customisation status.")
    customisation.status = status
    customisation.creator_response = (creator_response or "").strip()
    customisation.reviewed_by = reviewer
    customisation.reviewed_at = timezone.now()
    customisation.save(
        update_fields=["status", "creator_response", "reviewed_by", "reviewed_at", "updated_at"]
    )
    if customisation.creator_response:
        CustomisationMessage.objects.create(
            customisation=customisation,
            sender_role=CustomisationMessage.SenderRole.CREATOR,
            sender=reviewer,
            message=customisation.creator_response,
        )
    return customisation


@transaction.atomic
def reply_to_customisation_clarification(
    *,
    profile: CustomerProfile,
    customisation: CustomisationRequest,
    message: str,
    reference_image=None,
) -> CustomisationMessage:
    """Allow the owning customer to reply when status is needs_clarification, returning it to submitted (D-038)."""
    if customisation.customer_id != profile.pk:
        raise ValidationError("You do not have permission to reply to this customisation request.")
    if customisation.status != CustomisationRequest.Status.NEEDS_CLARIFICATION:
        raise ValidationError("Replies are only accepted when the creator requests clarification.")

    cleaned = (message or "").strip()
    if len(cleaned) < 2:
        raise ValidationError("Please enter your clarification reply.")

    sanitized_image = None
    if reference_image is not None:
        sanitized_image = validate_and_sanitize_image(
            reference_image,
            max_bytes=getattr(settings, "CUSTOMISATION_IMAGE_MAX_BYTES", 5 * 1024 * 1024),
            max_width=getattr(settings, "CUSTOMISATION_IMAGE_MAX_WIDTH", 4000),
            max_height=getattr(settings, "CUSTOMISATION_IMAGE_MAX_HEIGHT", 4000),
        )

    reply = CustomisationMessage.objects.create(
        customisation=customisation,
        sender_role=CustomisationMessage.SenderRole.CUSTOMER,
        sender=profile.user,
        message=cleaned,
        reference_image=sanitized_image,
    )
    customisation.status = CustomisationRequest.Status.SUBMITTED
    customisation.save(update_fields=["status", "updated_at"])
    return reply


def _generate_order_reference() -> str:
    prefix = timezone.now().strftime("AG-%Y%m%d-")
    for _ in range(10):
        candidate = f"{prefix}{secrets.token_hex(3).upper()}"
        if not Order.objects.filter(order_reference=candidate).exists():
            return candidate
    raise RuntimeError("Could not generate a unique order reference.")


def _record_order_status(
    *,
    order: Order,
    new_status: str,
    note: str = "",
    changed_by=None,
) -> OrderStatusHistory:
    old_status = order.status
    order.status = new_status
    order.save(update_fields=["status", "updated_at"])
    return OrderStatusHistory.objects.create(
        order=order,
        old_status=old_status,
        new_status=new_status,
        note=note,
        changed_by=changed_by,
    )


def _release_order_reserved_stock(*, order: Order, reason: str, actor=None) -> None:
    if not order.stock_reserved:
        return
    for item in order.items.select_related("product").all():
        if item.product is not None:
            release_stock(
                product=item.product,
                quantity=item.quantity,
                reason=reason,
                actor=actor,
                order_reference=order.order_reference,
            )
    order.stock_reserved = False
    order.save(update_fields=["stock_reserved", "updated_at"])


@transaction.atomic
def submit_order_request(
    *,
    profile: CustomerProfile,
    address: CustomerAddress,
    customer_note: str = "",
    customisation_ids: list[int] | None = None,
) -> Order:
    """Convert customer's OrderPrepItems into a snapshotted Order awaiting creator quote (FR-050 to FR-059).

    Stock is validated against sellable_quantity here and reserved when the creator issues a quote (D-030).
    """
    if address.customer_id != profile.pk:
        raise ValidationError("Selected delivery address does not belong to your account.")

    prep_items = list(
        OrderPrepItem.objects.filter(customer=profile)
        .select_related("product", "product__category", "product__inventory", "option")
    )
    if not prep_items:
        raise ValidationError("Your order request bag is empty.")

    # Aggregate quantities per product to verify sellable stock across options
    product_totals: dict[int, tuple[Product, int]] = {}
    for prep in prep_items:
        _validate_product_and_option(prep.product, prep.option)
        if prep.quantity <= 0:
            raise ValidationError("Item quantity must be at least 1.")
        if prep.product_id in product_totals:
            prod, qty = product_totals[prep.product_id]
            product_totals[prep.product_id] = (prod, qty + prep.quantity)
        else:
            product_totals[prep.product_id] = (prep.product, prep.quantity)

    for product, total_qty in product_totals.values():
        sellable = _get_sellable_quantity(product)
        if sellable < total_qty:
            raise ValidationError(
                f"Insufficient available stock for '{product.name}' (requested {total_qty}, available {sellable})."
            )

    order = Order.objects.create(
        customer=profile,
        order_reference=_generate_order_reference(),
        status=Order.Status.SUBMITTED_PENDING_REVIEW,
        shipping_recipient_name=address.recipient_name,
        shipping_address_line_1=address.address_line_1,
        shipping_address_line_2=address.address_line_2,
        shipping_landmark=address.landmark,
        shipping_city=address.city,
        shipping_state=address.state,
        shipping_postal_code=address.postal_code,
        shipping_country=address.country,
        customer_note=(customer_note or "").strip(),
        currency="INR",
    )

    items_subtotal = Decimal("0.00")
    for prep in prep_items:
        unit_price = calculate_effective_price(prep.product, prep.option)
        line_total = unit_price * prep.quantity
        option_snapshot = (
            f"{prep.option.label}: {prep.option.value} (+INR {prep.option.price_adjustment})"
            if prep.option
            else ""
        )
        OrderItem.objects.create(
            order=order,
            product=prep.product,
            option=prep.option,
            product_name_snapshot=prep.product.name,
            option_snapshot=option_snapshot,
            unit_price_snapshot=unit_price,
            quantity=prep.quantity,
            line_total_snapshot=line_total,
        )
        items_subtotal += line_total

    order.items_subtotal_snapshot = items_subtotal
    order.grand_total = items_subtotal
    order.save(update_fields=["items_subtotal_snapshot", "grand_total", "updated_at"])

    if customisation_ids:
        CustomisationRequest.objects.filter(
            pk__in=customisation_ids,
            customer=profile,
            order__isnull=True,
        ).update(order=order)

    OrderStatusHistory.objects.create(
        order=order,
        old_status="",
        new_status=Order.Status.SUBMITTED_PENDING_REVIEW,
        note="Order request submitted by customer.",
        changed_by=profile.user,
    )

    OrderPrepItem.objects.filter(customer=profile).delete()
    notify_order_event(order=order, event_type=NotificationLog.EventType.ORDER_SUBMITTED)
    return order


@transaction.atomic
def issue_order_quote(
    *,
    order: Order,
    shipping_amount: Decimal,
    extra_charges_amount: Decimal = Decimal("0.00"),
    notes: str = "",
    validity_hours: int = 72,
    actor=None,
) -> OrderQuote:
    """Creator issues an immutable versioned final quote and reserves stock (FR-052 to FR-058, D-030, D-033)."""
    allowed_statuses = {
        Order.Status.SUBMITTED_PENDING_REVIEW,
        Order.Status.AWAITING_CUSTOMER_QUOTE_DECISION,
        Order.Status.QUOTE_REJECTED,
    }
    if order.status not in allowed_statuses:
        raise ValidationError(
            f"Cannot issue a quote while order is in '{order.get_status_display()}' status."
        )
    if shipping_amount < Decimal("0.00"):
        raise ValidationError("Shipping amount cannot be negative.")
    if extra_charges_amount < Decimal("0.00"):
        raise ValidationError("Additional charges cannot be negative.")
    if validity_hours < 1 or validity_hours > 720:
        raise ValidationError("Quote validity must be between 1 and 720 hours.")

    # Reserve stock if not already reserved for this order (avoid double-reserving on quote revision)
    if not order.stock_reserved:
        order_items = list(order.items.select_related("product").all())
        if not order_items:
            raise ValidationError("Cannot issue a quote for an order with no items.")
        for item in order_items:
            if item.product is None:
                raise ValidationError(
                    f"Cannot reserve stock because product '{item.product_name_snapshot}' no longer exists."
                )
            reserve_stock(
                product=item.product,
                quantity=item.quantity,
                reason=f"Reserved for quote on {order.order_reference}",
                actor=actor,
                order_reference=order.order_reference,
            )
        order.stock_reserved = True

    # Supersede any prior active pending quote without mutating historical amounts
    now = timezone.now()
    OrderQuote.objects.filter(
        order=order,
        is_active=True,
        decision=OrderQuote.Decision.PENDING,
    ).update(
        is_active=False,
        decision=OrderQuote.Decision.SUPERSEDED,
        decided_at=now,
    )
    OrderQuote.objects.filter(order=order, is_active=True).update(is_active=False)

    last_version = order.quotes.aggregate(max_v=Max("version"))["max_v"] or 0
    next_version = last_version + 1
    items_subtotal = order.items_subtotal_snapshot
    taxable_base = items_subtotal + shipping_amount + extra_charges_amount

    # Apply configured tax ONLY if explicitly enabled in TaxInvoiceSettings (D-034, FR-104, FR-105)
    tax_cfg = TaxInvoiceSettings.get_solo()
    if tax_cfg.gst_enabled and tax_cfg.tax_rate_percent > Decimal("0.00"):
        tax_label_snapshot = (tax_cfg.tax_label or "GST").strip()
        tax_rate_percent_snapshot = tax_cfg.tax_rate_percent
        tax_amount = (
            taxable_base * tax_rate_percent_snapshot / Decimal("100.00")
        ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    else:
        tax_label_snapshot = ""
        tax_rate_percent_snapshot = Decimal("0.00")
        tax_amount = Decimal("0.00")

    total = taxable_base + tax_amount
    expires_at = now + timedelta(hours=validity_hours)

    quote = OrderQuote.objects.create(
        order=order,
        version=next_version,
        items_subtotal=items_subtotal,
        shipping_amount=shipping_amount,
        extra_charges_amount=extra_charges_amount,
        tax_label_snapshot=tax_label_snapshot,
        tax_rate_percent_snapshot=tax_rate_percent_snapshot,
        tax_amount=tax_amount,
        total=total,
        notes=(notes or "").strip(),
        expires_at=expires_at,
        is_active=True,
        decision=OrderQuote.Decision.PENDING,
        created_by=actor,
    )

    order.shipping_amount = shipping_amount
    order.extra_charges_amount = extra_charges_amount
    order.tax_label_snapshot = tax_label_snapshot
    order.tax_rate_percent_snapshot = tax_rate_percent_snapshot
    order.tax_amount = tax_amount
    order.grand_total = total
    order.save(
        update_fields=[
            "shipping_amount",
            "extra_charges_amount",
            "tax_label_snapshot",
            "tax_rate_percent_snapshot",
            "tax_amount",
            "grand_total",
            "stock_reserved",
            "updated_at",
        ]
    )

    _record_order_status(
        order=order,
        new_status=Order.Status.AWAITING_CUSTOMER_QUOTE_DECISION,
        note=f"Final quote v{quote.version} issued (INR {quote.total}, valid {validity_hours}h).",
        changed_by=actor,
    )
    notify_order_event(
        order=order,
        event_type=NotificationLog.EventType.QUOTE_ISSUED,
        quote=quote,
    )
    return quote


@transaction.atomic
def expire_quote_if_needed(quote: OrderQuote) -> bool:
    """If an active pending quote has passed expires_at, mark expired and release reserved stock (D-030, D-033)."""
    if (
        quote.is_active
        and quote.decision == OrderQuote.Decision.PENDING
        and timezone.now() > quote.expires_at
    ):
        quote.decision = OrderQuote.Decision.EXPIRED
        quote.is_active = False
        quote.decided_at = timezone.now()
        quote.save(update_fields=["decision", "is_active", "decided_at"])

        order = quote.order
        _release_order_reserved_stock(
            order=order,
            reason=f"Quote v{quote.version} expired on {order.order_reference}",
        )
        if order.status == Order.Status.AWAITING_CUSTOMER_QUOTE_DECISION:
            _record_order_status(
                order=order,
                new_status=Order.Status.SUBMITTED_PENDING_REVIEW,
                note=f"Quote v{quote.version} expired; reserved stock released.",
            )
        return True
    return False


@transaction.atomic
def approve_order_quote(*, profile: CustomerProfile, order: Order, quote_id: int) -> OrderQuote:
    """Customer approves the currently active non-expired quote -> awaiting_payment (FR-056, FR-057)."""
    if order.customer_id != profile.pk:
        raise ValidationError("You do not have permission to decide on this order.")

    quote = OrderQuote.objects.select_for_update().get(pk=quote_id, order=order)
    if expire_quote_if_needed(quote):
        raise ValidationError(
            "This quote has expired. Please contact the creator for a revised quote."
        )
    if not quote.is_active or quote.decision != OrderQuote.Decision.PENDING:
        raise ValidationError("Only the currently active pending quote can be approved.")
    if order.status != Order.Status.AWAITING_CUSTOMER_QUOTE_DECISION:
        raise ValidationError("This order is not awaiting a quote decision.")

    quote.decision = OrderQuote.Decision.APPROVED
    quote.decided_at = timezone.now()
    quote.save(update_fields=["decision", "decided_at"])

    _record_order_status(
        order=order,
        new_status=Order.Status.AWAITING_PAYMENT,
        note=f"Customer approved final quote v{quote.version} (INR {quote.total}).",
        changed_by=profile.user,
    )
    return quote


@transaction.atomic
def reject_order_quote(*, profile: CustomerProfile, order: Order, quote_id: int) -> OrderQuote:
    """Customer rejects the currently active quote -> releases reserved stock (FR-056, D-030)."""
    if order.customer_id != profile.pk:
        raise ValidationError("You do not have permission to decide on this order.")

    quote = OrderQuote.objects.select_for_update().get(pk=quote_id, order=order)
    if expire_quote_if_needed(quote):
        raise ValidationError("This quote has already expired.")
    if not quote.is_active or quote.decision != OrderQuote.Decision.PENDING:
        raise ValidationError("Only the currently active pending quote can be rejected.")
    if order.status != Order.Status.AWAITING_CUSTOMER_QUOTE_DECISION:
        raise ValidationError("This order is not awaiting a quote decision.")

    quote.decision = OrderQuote.Decision.REJECTED
    quote.is_active = False
    quote.decided_at = timezone.now()
    quote.save(update_fields=["decision", "is_active", "decided_at"])

    _release_order_reserved_stock(
        order=order,
        reason=f"Customer rejected quote v{quote.version} on {order.order_reference}",
        actor=profile.user,
    )
    _record_order_status(
        order=order,
        new_status=Order.Status.QUOTE_REJECTED,
        note=f"Customer rejected quote v{quote.version}; reserved stock released.",
        changed_by=profile.user,
    )
    return quote


ALLOWED_FULFILMENT_TRANSITIONS: dict[str, set[str]] = {
    Order.Status.PAYMENT_VERIFIED: {Order.Status.PROCESSING, Order.Status.SHIPPED},
    Order.Status.PROCESSING: {Order.Status.SHIPPED},
    Order.Status.SHIPPED: {Order.Status.DELIVERED},
    Order.Status.DELIVERED: {Order.Status.CLOSED},
}


@transaction.atomic
def transition_order_fulfilment_status(
    *,
    order: Order,
    new_status: str,
    note: str = "",
    actor=None,
) -> Order:
    """Controlled creator-only fulfilment status transitions after payment verification (FR-065, FR-081)."""
    allowed = ALLOWED_FULFILMENT_TRANSITIONS.get(order.status, set())
    if new_status not in allowed:
        raise ValidationError(
            f"Cannot move order from '{order.get_status_display()}' to '{new_status}'. "
            "Payment must be manually verified before fulfilment."
        )
    _record_order_status(
        order=order,
        new_status=new_status,
        note=(note or f"Status updated to {new_status} by creator.").strip(),
        changed_by=actor,
    )
    if new_status == Order.Status.SHIPPED:
        notify_order_event(
            order=order,
            event_type=NotificationLog.EventType.ORDER_SHIPPED,
            shipment=getattr(order, "shipment", None),
        )
    return order
