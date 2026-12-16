"""Django Unfold Studio Dashboard callback for /admin/ (zero customer PII)."""
from django.db.models import F
from django.urls import reverse

from apps.catalog.models import Product
from apps.inventory.models import InventoryItem
from apps.orders.models import CustomisationRequest, Order
from apps.payments.models import PaymentSubmission


def studio_dashboard_callback(request, context):
    """Inject modern Creator Studio KPI cards, quick actions, and needs-attention queue."""
    pending_quotes_qs = Order.objects.filter(status=Order.Status.SUBMITTED_PENDING_REVIEW).order_by("-created_at")
    pending_payments_qs = PaymentSubmission.objects.select_related("order").filter(
        status=PaymentSubmission.Status.PENDING
    ).order_by("-submitted_at")
    pending_customisations_count = CustomisationRequest.objects.filter(
        status=CustomisationRequest.Status.SUBMITTED
    ).count()
    low_stock_count = (
        InventoryItem.objects.filter(
            product__publication_status=Product.PublicationStatus.PUBLISHED
        )
        .annotate(sellable=F("available_quantity") - F("reserved_quantity"))
        .filter(sellable__lte=2)
        .count()
    )
    published_count = Product.objects.filter(publication_status=Product.PublicationStatus.PUBLISHED).count()

    context["studio_kpis"] = [
        {
            "label": "Pending Quotes",
            "value": pending_quotes_qs.count(),
            "hint": "Orders awaiting shipping quote",
            "url": reverse("admin:orders_order_changelist") + "?status__exact=submitted_pending_review",
            "tone": "amber" if pending_quotes_qs.exists() else "emerald",
        },
        {
            "label": "Payments to Verify",
            "value": pending_payments_qs.count(),
            "hint": "Manual UPI / bank checks",
            "url": reverse("admin:payments_paymentsubmission_changelist") + "?status__exact=pending",
            "tone": "amber" if pending_payments_qs.exists() else "emerald",
        },
        {
            "label": "Low Stock",
            "value": low_stock_count,
            "hint": "Published artworks <= 2 left",
            "url": reverse("admin:inventory_inventoryitem_changelist"),
            "tone": "amber" if low_stock_count > 0 else "emerald",
        },
        {
            "label": "Published Artworks",
            "value": published_count,
            "hint": f"{pending_customisations_count} customisation(s) pending",
            "url": reverse("admin:catalog_product_changelist"),
            "tone": "emerald",
        },
    ]

    context["studio_quick_actions"] = [
        {"label": "Add Artwork", "icon": "add_photo_alternate", "url": reverse("admin:catalog_product_add"), "primary": True},
        {"label": "Orders & Quotes", "icon": "receipt_long", "url": reverse("admin:orders_order_changelist"), "primary": False},
        {"label": "Verify Payments", "icon": "payments", "url": reverse("admin:payments_paymentsubmission_changelist"), "primary": False},
        {"label": "Analytics", "icon": "monitoring", "url": reverse("analytics:dashboard"), "primary": False},
        {"label": "View Storefront", "icon": "storefront", "url": reverse("core:home"), "primary": False},
    ]

    context["studio_pending_orders"] = [
        {
            "ref": order.order_reference,
            "subtotal": order.items_subtotal_snapshot,
            "city": order.shipping_city,
            "url": reverse("admin:orders_order_issue_quote", args=[order.pk]),
        }
        for order in pending_quotes_qs[:5]
    ]
    context["studio_pending_payments"] = [
        {
            "ref": sub.order.order_reference,
            "method": sub.get_method_display(),
            "txn": sub.transaction_reference,
            "url": reverse("admin:payments_paymentsubmission_verify", args=[sub.pk]),
        }
        for sub in pending_payments_qs[:5]
    ]
    return context
