"""Operational analytics queries for the creator (FR-106, D-010).

Strictly aggregates business metrics without exposing customer PII (06-SECURITY).
Revenue is counted ONLY from orders with manually verified payment or later fulfilment states.
"""
from datetime import timedelta
from decimal import Decimal

from django.db.models import Count, F, Sum
from django.utils import timezone

from apps.catalog.models import Product
from apps.inventory.models import InventoryItem
from apps.orders.models import CustomisationRequest, Order, OrderItem
from apps.payments.models import PaymentSubmission
from apps.wishlist.models import WishlistItem

VERIFIED_REVENUE_STATUSES = {
    Order.Status.PAYMENT_VERIFIED,
    Order.Status.PROCESSING,
    Order.Status.SHIPPED,
    Order.Status.DELIVERED,
    Order.Status.CLOSED,
}

PERIOD_DAYS: dict[str, int | None] = {
    "7d": 7,
    "30d": 30,
    "90d": 90,
    "all": None,
}


def build_creator_analytics(period: str = "30d") -> dict:
    if period not in PERIOD_DAYS:
        period = "30d"

    days = PERIOD_DAYS[period]
    orders_qs = Order.objects.all()
    if days is not None:
        cutoff = timezone.now() - timedelta(days=days)
        orders_qs = orders_qs.filter(created_at__gte=cutoff)

    verified_orders_qs = orders_qs.filter(status__in=VERIFIED_REVENUE_STATUSES)
    verified_revenue = verified_orders_qs.aggregate(total=Sum("grand_total"))["total"] or Decimal("0.00")

    pending_quote_value = (
        orders_qs.filter(
            status__in=[
                Order.Status.AWAITING_CUSTOMER_QUOTE_DECISION,
                Order.Status.AWAITING_PAYMENT,
                Order.Status.PAYMENT_UNDER_REVIEW,
            ]
        ).aggregate(total=Sum("grand_total"))["total"]
        or Decimal("0.00")
    )

    status_label_map = dict(Order.Status.choices)
    raw_status_counts = list(
        orders_qs.values("status").annotate(count=Count("id")).order_by("-count")
    )
    status_breakdown = [
        {
            "status": row["status"],
            "label": status_label_map.get(row["status"], row["status"]),
            "count": row["count"],
        }
        for row in raw_status_counts
    ]

    # Pending creator operational actions (always current across all time)
    pending_actions = {
        "orders_awaiting_quote": Order.objects.filter(
            status=Order.Status.SUBMITTED_PENDING_REVIEW
        ).count(),
        "payments_awaiting_verification": PaymentSubmission.objects.filter(
            status=PaymentSubmission.Status.PENDING
        ).count(),
        "customisations_awaiting_review": CustomisationRequest.objects.filter(
            status=CustomisationRequest.Status.SUBMITTED
        ).count(),
    }

    # Popular artworks by ordered quantity (across verified & active orders)
    top_ordered = list(
        OrderItem.objects.filter(order__in=orders_qs)
        .values("product_name_snapshot")
        .annotate(total_qty=Sum("quantity"), order_count=Count("order", distinct=True))
        .order_by("-total_qty", "-order_count")[:5]
    )

    top_wishlisted = list(
        WishlistItem.objects.values("product__name")
        .annotate(wishlist_count=Count("id"))
        .order_by("-wishlist_count")[:5]
    )

    # Inventory health
    inv_qs = InventoryItem.objects.select_related("product").filter(
        product__publication_status=Product.PublicationStatus.PUBLISHED
    )
    low_stock_items = [
        item for item in inv_qs if 0 < item.sellable_quantity <= 2
    ]
    out_of_stock_items = [
        item for item in inv_qs if item.sellable_quantity == 0
    ]
    total_reserved = InventoryItem.objects.aggregate(total=Sum("reserved_quantity"))["total"] or 0

    return {
        "period": period,
        "total_orders": orders_qs.count(),
        "verified_order_count": verified_orders_qs.count(),
        "verified_revenue": verified_revenue,
        "pending_quote_value": pending_quote_value,
        "status_breakdown": status_breakdown,
        "pending_actions": pending_actions,
        "top_ordered": top_ordered,
        "top_wishlisted": top_wishlisted,
        "low_stock_items": low_stock_items,
        "out_of_stock_items": out_of_stock_items,
        "total_reserved": total_reserved,
        "published_product_count": Product.objects.filter(
            publication_status=Product.PublicationStatus.PUBLISHED
        ).count(),
    }
