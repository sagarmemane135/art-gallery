from django.contrib import admin
from django.urls import reverse
from django.utils import timezone
from django.utils.html import format_html
from unfold.admin import ModelAdmin

from .models import CustomisationRequest, OrderPrepItem


@admin.register(OrderPrepItem)
class OrderPrepItemAdmin(ModelAdmin):
    list_display = ("customer", "product", "option", "quantity", "updated_at")
    search_fields = ("customer__user__email", "product__name")
    readonly_fields = ("created_at", "updated_at")


@admin.register(CustomisationRequest)
class CustomisationRequestAdmin(ModelAdmin):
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
