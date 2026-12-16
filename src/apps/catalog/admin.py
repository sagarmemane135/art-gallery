from django import forms
from django.contrib import admin, messages
from django.core.exceptions import ValidationError
from django.utils.html import format_html
from unfold.admin import ModelAdmin, StackedInline
from unfold.decorators import display

from .media_utils import validate_and_sanitize_image
from .models import CatalogPriceAuditLog, Category, Product, ProductImage, ProductOption
from .services import (
    archive_product,
    publish_product,
    record_option_price_change,
    record_product_price_change,
    unpublish_product,
)


class ProductOptionInline(StackedInline):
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


class ProductImageInline(StackedInline):
    model = ProductImage
    form = ProductImageAdminForm
    extra = 0
    verbose_name = "Artwork image"
    verbose_name_plural = "Artwork images"
    readonly_fields = ("image_preview",)
    fields = ("image_preview", "image", "alt_text", "is_primary", "display_order")

    @admin.display(description="Preview")
    def image_preview(self, obj: ProductImage) -> str:
        if obj and obj.pk and obj.image:
            return format_html(
                '<div class="ag-img-preview-box">'
                '<a href="{}" target="_blank" rel="noopener" title="Open full image">'
                '<img src="{}" alt="{}" class="ag-img-preview">'
                "</a>"
                '<span class="ag-img-preview-caption">Uploaded &middot; tap to view full size</span>'
                "</div>",
                obj.image.url,
                obj.image.url,
                obj.alt_text or obj.product.name,
            )
        return format_html(
            '<div class="ag-img-preview-box">'
            '<div class="ag-img-preview-placeholder">Select an image below to preview</div>'
            "</div>"
        )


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
        "primary_thumbnail",
        "name",
        "category",
        "base_price",
        "publication_status_badge",
        "is_customisable",
        "updated_at",
    )
    list_display_links = ("primary_thumbnail", "name")
    list_filter = ("publication_status", "category", "is_customisable")
    search_fields = ("name", "slug", "description")
    prepopulated_fields = {"slug": ("name",)}
    readonly_fields = ("created_at", "updated_at")
    fieldsets = (
        (
            "Artwork Details",
            {
                "fields": ("category", "name", "slug", "description"),
            },
        ),
        (
            "Pricing & Customisation",
            {
                "fields": ("base_price", "is_customisable"),
            },
        ),
        (
            "Publication & Timestamps",
            {
                "fields": ("publication_status", "created_at", "updated_at"),
            },
        ),
    )
    inlines = [ProductImageInline, ProductOptionInline]
    actions = ["action_publish", "action_unpublish", "action_archive"]

    @display(
        description="Status",
        label={
            Product.PublicationStatus.PUBLISHED: "success",
            Product.PublicationStatus.DRAFT: "warning",
            Product.PublicationStatus.UNPUBLISHED: "info",
            Product.PublicationStatus.ARCHIVED: "danger",
        },
    )
    def publication_status_badge(self, obj: Product) -> str:
        return obj.publication_status

    @admin.display(description="Image")
    def primary_thumbnail(self, obj: Product) -> str:
        img = obj.images.order_by("-is_primary", "display_order", "id").first()
        if img and img.image:
            return format_html(
                '<img src="{}" alt="{}" class="ag-list-thumb">',
                img.image.url,
                img.alt_text or obj.name,
            )
        return format_html('<span class="ag-list-thumb-empty">No img</span>')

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
