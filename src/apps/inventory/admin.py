from django import forms
from django.contrib import admin
from django.core.exceptions import ValidationError
from django.utils.html import format_html
from unfold.admin import ModelAdmin

from .models import InventoryItem, StockMovement
from .services import adjust_stock


class InventoryItemAdminForm(forms.ModelForm):
    adjustment_reason = forms.CharField(
        max_length=255,
        required=False,
        help_text="Required when changing available quantity (recorded in Stock Movements).",
    )

    class Meta:
        model = InventoryItem
        fields = ("product", "available_quantity", "adjustment_reason")

    def clean(self):
        cleaned = super().clean()
        new_qty = cleaned.get("available_quantity")
        reason = (cleaned.get("adjustment_reason") or "").strip()
        if self.instance.pk and new_qty is not None:
            if new_qty < self.instance.reserved_quantity:
                self.add_error(
                    "available_quantity",
                    f"Cannot be less than currently reserved quantity ({self.instance.reserved_quantity}).",
                )
            if new_qty != self.instance.available_quantity and not reason:
                self.add_error(
                    "adjustment_reason",
                    "Please enter a reason for changing stock quantity.",
                )
        return cleaned


@admin.register(InventoryItem)
class InventoryItemAdmin(ModelAdmin):
    form = InventoryItemAdminForm
    list_display = (
        "product_with_thumb",
        "available_quantity",
        "reserved_quantity",
        "sellable_quantity_display",
        "updated_at",
    )
    list_display_links = ("product_with_thumb",)
    search_fields = ("product__name", "product__slug")
    readonly_fields = ("reserved_quantity", "updated_at")

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("product").prefetch_related("product__images")

    @admin.display(description="Product", ordering="product__name")
    def product_with_thumb(self, obj: InventoryItem) -> str:
        images = list(obj.product.images.all())
        images.sort(key=lambda img: (not img.is_primary, img.display_order, img.pk))
        if images and images[0].image:
            return format_html(
                '<span class="ag-inline-thumb-cell">'
                '<img src="{}" alt="{}" class="ag-inline-thumb">'
                "<span>{}</span>"
                "</span>",
                images[0].image.url,
                images[0].alt_text or obj.product.name,
                obj.product.name,
            )
        return obj.product.name

    @admin.display(description="Sellable")
    def sellable_quantity_display(self, obj: InventoryItem) -> int:
        return obj.sellable_quantity

    def save_model(self, request, obj: InventoryItem, form, change: bool) -> None:
        reason = (form.cleaned_data.get("adjustment_reason") or "").strip() or "Initial stock setup"
        if change:
            adjust_stock(
                product=obj.product,
                new_available_quantity=obj.available_quantity,
                reason=reason,
                actor=request.user,
            )
        else:
            initial_qty = obj.available_quantity
            obj.available_quantity = 0
            super().save_model(request, obj, form, change)
            if initial_qty > 0:
                adjust_stock(
                    product=obj.product,
                    new_available_quantity=initial_qty,
                    reason=reason,
                    actor=request.user,
                )


@admin.register(StockMovement)
class StockMovementAdmin(ModelAdmin):
    list_display = (
        "inventory_item",
        "movement_type",
        "quantity_delta",
        "order_reference",
        "reason",
        "created_by",
        "created_at",
    )
    list_filter = ("movement_type", "created_at")
    search_fields = ("inventory_item__product__name", "order_reference", "reason")
    readonly_fields = (
        "inventory_item",
        "movement_type",
        "quantity_delta",
        "reason",
        "order_reference",
        "created_by",
        "created_at",
    )

    def has_add_permission(self, request) -> bool:
        return False

    def has_change_permission(self, request, obj=None) -> bool:
        return False

    def has_delete_permission(self, request, obj=None) -> bool:
        return False
