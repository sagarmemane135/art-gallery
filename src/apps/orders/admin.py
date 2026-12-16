from decimal import Decimal
import re
from urllib.parse import urlencode

from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import path, reverse
from django.utils import timezone
from django.utils.html import format_html
from unfold.admin import ModelAdmin, StackedInline

from .forms import IssueQuoteForm
from .models import (
    CustomisationMessage,
    CustomisationRequest,
    Order,
    OrderItem,
    OrderPrepItem,
    OrderQuote,
    OrderStatusHistory,
    ShipmentRecord,
)
from .services import (
    expire_quote_if_needed,
    issue_order_quote,
    transition_order_fulfilment_status,
)


@admin.register(OrderPrepItem)
class OrderPrepItemAdmin(ModelAdmin):
    list_display = ("customer", "product", "option", "quantity", "updated_at")
    search_fields = ("customer__user__email", "product__name")
    readonly_fields = ("created_at", "updated_at")


class OrderItemInline(StackedInline):
    model = OrderItem
    extra = 0
    can_delete = False
    readonly_fields = (
        "product_name_snapshot",
        "option_snapshot",
        "unit_price_snapshot",
        "quantity",
        "line_total_snapshot",
    )
    fields = readonly_fields

    def has_add_permission(self, request, obj=None) -> bool:
        return False


class OrderQuoteInline(StackedInline):
    model = OrderQuote
    extra = 0
    can_delete = False
    readonly_fields = (
        "version",
        "items_subtotal",
        "shipping_amount",
        "extra_charges_amount",
        "total",
        "notes",
        "expires_at",
        "is_active",
        "decision",
        "decided_at",
        "created_by",
        "created_at",
    )
    fields = readonly_fields

    def has_add_permission(self, request, obj=None) -> bool:
        return False


class OrderStatusHistoryInline(StackedInline):
    model = OrderStatusHistory
    extra = 0
    can_delete = False
    readonly_fields = ("old_status", "new_status", "note", "changed_by", "created_at")
    fields = readonly_fields

    def has_add_permission(self, request, obj=None) -> bool:
        return False


class ShipmentRecordInline(StackedInline):
    model = ShipmentRecord
    extra = 0
    fields = ("carrier_name", "tracking_number", "tracking_url", "dispatched_at", "delivered_at", "notes")


@admin.register(Order)
class OrderAdmin(ModelAdmin):
    list_display = (
        "order_reference",
        "customer",
        "status",
        "items_subtotal_snapshot",
        "shipping_amount",
        "grand_total",
        "stock_reserved",
        "issue_quote_link",
        "created_at",
    )
    list_filter = ("status", "stock_reserved", "created_at")
    search_fields = (
        "order_reference",
        "customer__user__email",
        "shipping_recipient_name",
        "shipping_city",
        "shipping_postal_code",
    )
    readonly_fields = (
        "order_reference",
        "customer",
        "status",
        "issue_quote_link",
        "customer_whatsapp_link",
        "shipping_recipient_name",
        "shipping_address_line_1",
        "shipping_address_line_2",
        "shipping_landmark",
        "shipping_city",
        "shipping_state",
        "shipping_postal_code",
        "shipping_country",
        "customer_note",
        "currency",
        "items_subtotal_snapshot",
        "shipping_amount",
        "extra_charges_amount",
        "grand_total",
        "stock_reserved",
        "created_at",
        "updated_at",
    )
    fieldsets = (
        ("Order Summary", {"fields": ("order_reference", "customer", "status", "issue_quote_link", "customer_whatsapp_link", "stock_reserved")}),
        (
            "Delivery Address Snapshot",
            {
                "fields": (
                    "shipping_recipient_name",
                    "shipping_address_line_1",
                    "shipping_address_line_2",
                    "shipping_landmark",
                    "shipping_city",
                    "shipping_state",
                    "shipping_postal_code",
                    "shipping_country",
                )
            },
        ),
        (
            "Totals & Notes",
            {
                "fields": (
                    "currency",
                    "items_subtotal_snapshot",
                    "shipping_amount",
                    "extra_charges_amount",
                    "grand_total",
                    "customer_note",
                )
            },
        ),
        ("Timestamps", {"fields": ("created_at", "updated_at")}),
    )
    inlines = [OrderItemInline, OrderQuoteInline, ShipmentRecordInline, OrderStatusHistoryInline]
    actions = [
        "action_mark_processing",
        "action_mark_shipped",
        "action_mark_delivered",
        "action_mark_closed",
    ]

    def _run_fulfilment_action(self, request, queryset, target_status: str, label: str):
        updated = 0
        for order in queryset:
            try:
                transition_order_fulfilment_status(
                    order=order,
                    new_status=target_status,
                    actor=request.user,
                )
                updated += 1
            except ValidationError as exc:
                self.message_user(
                    request,
                    f"{order.order_reference}: {exc.messages[0]}",
                    level=messages.ERROR,
                )
        if updated:
            self.message_user(request, f"Marked {updated} order(s) as {label}.")

    @admin.action(description="Mark selected orders as Processing")
    def action_mark_processing(self, request, queryset):
        self._run_fulfilment_action(request, queryset, Order.Status.PROCESSING, "Processing")

    @admin.action(description="Mark selected orders as Shipped")
    def action_mark_shipped(self, request, queryset):
        self._run_fulfilment_action(request, queryset, Order.Status.SHIPPED, "Shipped")

    @admin.action(description="Mark selected orders as Delivered")
    def action_mark_delivered(self, request, queryset):
        self._run_fulfilment_action(request, queryset, Order.Status.DELIVERED, "Delivered")

    @admin.action(description="Mark selected orders as Closed")
    def action_mark_closed(self, request, queryset):
        self._run_fulfilment_action(request, queryset, Order.Status.CLOSED, "Closed")

    def has_add_permission(self, request) -> bool:
        return False

    def has_delete_permission(self, request, obj=None) -> bool:
        return False

    def get_urls(self):
        urls = super().get_urls()
        custom = [
            path(
                "<int:order_id>/issue-quote/",
                self.admin_site.admin_view(self.issue_quote_view),
                name="orders_order_issue_quote",
            ),
        ]
        return custom + urls

    @admin.display(description="Customer WhatsApp")
    def customer_whatsapp_link(self, obj: Order) -> str:
        if not obj.pk or not obj.customer.whatsapp_number:
            return "Not provided"
        digits = re.sub(r"\D+", "", obj.customer.whatsapp_number)
        if not digits:
            return "Not provided"
        msg = urlencode({"text": f"Hello, regarding your Art Gallery order {obj.order_reference}:"})
        url = f"https://wa.me/{digits}?{msg}"
        return format_html('<a href="{}" target="_blank" rel="noopener">Open WhatsApp chat</a>', url)

    @admin.display(description="Final Quote")
    def issue_quote_link(self, obj: Order) -> str:
        if not obj.pk:
            return "-"
        allowed = {
            Order.Status.SUBMITTED_PENDING_REVIEW,
            Order.Status.AWAITING_CUSTOMER_QUOTE_DECISION,
            Order.Status.QUOTE_REJECTED,
        }
        if obj.status not in allowed:
            return "Locked"
        url = reverse("admin:orders_order_issue_quote", args=[obj.pk])
        label = "Revise quote" if obj.quotes.exists() else "Issue quote"
        return format_html('<a href="{}" style="font-weight:600;">{}</a>', url, label)

    def issue_quote_view(self, request, order_id: int):
        order = get_object_or_404(Order.objects.select_related("customer__user"), pk=order_id)
        if not self.has_change_permission(request, order):
            raise PermissionDenied

        active_quote = order.active_quote
        if active_quote:
            expire_quote_if_needed(active_quote)
            order.refresh_from_db()

        if request.method == "POST":
            form = IssueQuoteForm(request.POST)
            if form.is_valid():
                try:
                    quote = issue_order_quote(
                        order=order,
                        shipping_amount=form.cleaned_data["shipping_amount"],
                        extra_charges_amount=form.cleaned_data.get("extra_charges_amount")
                        or Decimal("0.00"),
                        notes=form.cleaned_data.get("notes", ""),
                        validity_hours=form.cleaned_data["validity_hours"],
                        actor=request.user,
                    )
                except ValidationError as exc:
                    form.add_error(None, exc.messages[0])
                else:
                    self.message_user(
                        request,
                        f"Issued final quote v{quote.version} (INR {quote.total}) for {order.order_reference}.",
                        level=messages.SUCCESS,
                    )
                    return redirect("admin:orders_order_change", order.pk)
        else:
            form = IssueQuoteForm(
                initial={
                    "shipping_amount": order.shipping_amount,
                    "extra_charges_amount": order.extra_charges_amount,
                    "validity_hours": 72,
                }
            )

        context = {
            **self.admin_site.each_context(request),
            "title": f"Issue Final Quote — {order.order_reference}",
            "order": order,
            "items": order.items.all(),
            "form": form,
            "opts": self.model._meta,
        }
        return render(request, "admin/orders/issue_quote.html", context)


class CustomisationMessageInline(StackedInline):
    model = CustomisationMessage
    extra = 0
    can_delete = False
    readonly_fields = ("sender_role", "message", "protected_message_image_link", "created_at")
    fields = readonly_fields

    def has_add_permission(self, request, obj=None) -> bool:
        return False

    @admin.display(description="Attachment (protected)")
    def protected_message_image_link(self, obj: CustomisationMessage) -> str:
        if not obj.pk or not obj.reference_image:
            return "None"
        url = reverse("orders:customisation_message_attachment", args=[obj.customisation_id, obj.pk])
        return format_html('<a href="{}" target="_blank" rel="noopener">View image</a>', url)


@admin.register(CustomisationRequest)
class CustomisationRequestAdmin(ModelAdmin):
    inlines = [CustomisationMessageInline]
    list_display = (
        "id",
        "customer",
        "product",
        "status",
        "has_reference_image",
        "reviewed_by",
        "created_at",
    )
    list_filter = ("status", "created_at")
    search_fields = ("customer__user__email", "product__name", "description")
    readonly_fields = (
        "customer",
        "product",
        "option",
        "description",
        "protected_reference_image_link",
        "reviewed_by",
        "reviewed_at",
        "created_at",
        "updated_at",
    )
    fields = (
        "customer",
        "product",
        "option",
        "description",
        "protected_reference_image_link",
        "status",
        "creator_response",
        "reviewed_by",
        "reviewed_at",
        "created_at",
        "updated_at",
    )

    @admin.display(boolean=True, description="Reference image")
    def has_reference_image(self, obj: CustomisationRequest) -> bool:
        return bool(obj.reference_image)

    @admin.display(description="Reference image (protected)")
    def protected_reference_image_link(self, obj: CustomisationRequest) -> str:
        if not obj.pk or not obj.reference_image:
            return "None"
        url = reverse("orders:customisation_attachment", args=[obj.pk])
        return format_html('<a href="{}" target="_blank" rel="noopener">View reference image</a>', url)

    def save_model(self, request, obj: CustomisationRequest, form, change: bool) -> None:
        if change and (
            "status" in form.changed_data or "creator_response" in form.changed_data
        ):
            obj.reviewed_by = request.user
            obj.reviewed_at = timezone.now()
        super().save_model(request, obj, form, change)
        if change and "creator_response" in form.changed_data and (obj.creator_response or "").strip():
            CustomisationMessage.objects.create(
                customisation=obj,
                sender_role=CustomisationMessage.SenderRole.CREATOR,
                sender=request.user,
                message=obj.creator_response.strip(),
            )
