from django import forms
from django.contrib import admin, messages
from django.core.exceptions import ValidationError
from unfold.admin import ModelAdmin, TabularInline

from .media_utils import validate_and_sanitize_image
from .models import CatalogPriceAuditLog, Category, Product, ProductImage, ProductOption
from .services import (
    archive_product,
    publish_product,
    record_option_price_change,
    record_product_price_change,
    unpublish_product,
)


class ProductOptionInline(TabularInline):
    model = ProductOption
    extra = 0
    fields = ("label", "value", "price_adjustment", "sku", "is_active", "display_order")


class ProductImageAdminForm(forms.ModelForm):
    class Meta:
        model = ProductImage
        fields = ("image", "alt_text", "display_order", "is_primary")
        widgets = {
            "image": forms.ClearableFileInput(attrs={"accept": "image/*"}),
        }

    def clean_image(self):
        uploaded = self.cleaned_data.get("image")
        if uploaded and hasattr(uploaded, "read") and "image" in self.changed_data:
            return validate_and_sanitize_image(uploaded)
        return uploaded


class ProductImageInline(TabularInline):
    model = ProductImage
    form = ProductImageAdminForm
    extra = 0
    fields = ("image", "alt_text", "display_order", "is_primary")


@admin.register(Category)
class CategoryAdmin(ModelAdmin):
    list_display = ("name", "slug", "is_active", "display_order", "updated_at")
    list_filter = ("is_active",)
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}
    ordering = ("display_order", "name")


@admin.register(Product)
class ProductAdmin(ModelAdmin):
    list_display = (
        "name",
        "category",
        "base_price",
        "publication_status",
        "is_customisable",
        "updated_at",
    )
    list_filter = ("publication_status", "category", "is_customisable")
    search_fields = ("name", "slug", "description")
    prepopulated_fields = {"slug": ("name",)}
    readonly_fields = ("created_at", "updated_at")
    inlines = [ProductImageInline, ProductOptionInline]
    actions = ["action_publish", "action_unpublish", "action_archive"]

    def save_model(self, request, obj: Product, form, change: bool) -> None:
        old_price = None
        if change and obj.pk:
            old_price = Product.objects.values_list("base_price", flat=True).get(pk=obj.pk)
        super().save_model(request, obj, form, change)
        if change:
            record_product_price_change(
                product=obj,
                old_price=old_price,
                new_price=obj.base_price,
                changed_by=request.user,
            )

    def save_formset(self, request, form, formset, change: bool) -> None:
        if formset.model is ProductOption:
            instances = formset.save(commit=False)
            for deleted_obj in formset.deleted_objects:
                deleted_obj.delete()
            for option in instances:
                old_adj = None
                is_existing = option.pk is not None
                if is_existing:
                    old_adj = ProductOption.objects.values_list(
                        "price_adjustment", flat=True
                    ).get(pk=option.pk)
                option.save()
                if is_existing:
                    record_option_price_change(
                        option=option,
                        old_adjustment=old_adj,
                        new_adjustment=option.price_adjustment,
                        changed_by=request.user,
                    )
            formset.save_m2m()
        else:
            super().save_formset(request, form, formset, change)

    @admin.action(description="Publish selected products")
    def action_publish(self, request, queryset):
        published_count = 0
        for product in queryset:
            try:
                publish_product(product)
                published_count += 1
            except ValidationError as exc:
                self.message_user(
                    request,
                    f"Could not publish '{product.name}': {exc.messages[0]}",
                    level=messages.ERROR,
                )
        if published_count:
            self.message_user(request, f"Published {published_count} product(s).")

    @admin.action(description="Unpublish selected products")
    def action_unpublish(self, request, queryset):
        count = 0
        for product in queryset:
            unpublish_product(product)
            count += 1
        self.message_user(request, f"Unpublished {count} product(s).")

    @admin.action(description="Archive selected products")
    def action_archive(self, request, queryset):
        count = 0
        for product in queryset:
            archive_product(product)
            count += 1
        self.message_user(request, f"Archived {count} product(s).")


@admin.register(CatalogPriceAuditLog)
class CatalogPriceAuditLogAdmin(ModelAdmin):
    list_display = (
        "product",
        "option",
        "field_changed",
        "old_value",
        "new_value",
        "changed_by",
        "changed_at",
    )
    list_filter = ("field_changed", "changed_at")
    search_fields = ("product__name", "changed_by__email")
    readonly_fields = (
        "product",
        "option",
        "field_changed",
        "old_value",
        "new_value",
        "changed_by",
        "changed_at",
    )

    def has_add_permission(self, request) -> bool:
        return False

    def has_change_permission(self, request, obj=None) -> bool:
        return False

    def has_delete_permission(self, request, obj=None) -> bool:
        return False
