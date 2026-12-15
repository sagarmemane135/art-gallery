from django.contrib import admin
from unfold.admin import ModelAdmin

from .models import StoreProfileSettings, TaxInvoiceSettings, TaxInvoiceSettingsAuditLog


@admin.register(StoreProfileSettings)
class StoreProfileSettingsAdmin(ModelAdmin):
    list_display = ("store_name", "whatsapp_number", "support_email", "updated_at")
    readonly_fields = ("updated_at",)
    fieldsets = (
        ("Store Identity & Homepage Copy", {"fields": ("store_name", "hero_eyebrow", "hero_heading", "hero_subheading")}),
        (
            "WhatsApp & Customer Support (Phase 1)",
            {
                "fields": (
                    "whatsapp_number",
                    "whatsapp_default_message",
                    "support_email",
                    "support_phone",
                    "support_hours_note",
                )
            },
        ),
        ("Metadata", {"fields": ("updated_at",)}),
    )

    def has_add_permission(self, request) -> bool:
        return not StoreProfileSettings.objects.exists()

    def has_delete_permission(self, request, obj=None) -> bool:
        return False


@admin.register(TaxInvoiceSettings)
class TaxInvoiceSettingsAdmin(ModelAdmin):
    list_display = ("business_legal_name", "gst_enabled", "tax_label", "tax_rate_percent", "updated_at")
    readonly_fields = ("updated_at",)
    fieldsets = (
        ("Business Identity", {"fields": ("business_legal_name", "business_address")}),
        (
            "Tax / GST Configuration (Non-GST by Default)",
            {"fields": ("gst_enabled", "gstin", "tax_label", "tax_rate_percent")},
        ),
        (
            "Document Titles & Wording",
            {
                "fields": (
                    "document_title_non_gst",
                    "document_title_gst",
                    "invoice_prefix",
                    "footer_note",
                )
            },
        ),
        ("Metadata", {"fields": ("updated_at",)}),
    )

    def has_add_permission(self, request) -> bool:
        return not TaxInvoiceSettings.objects.exists()

    def has_delete_permission(self, request, obj=None) -> bool:
        return False

    def save_model(self, request, obj: TaxInvoiceSettings, form, change: bool) -> None:
        super().save_model(request, obj, form, change)
        changed = ", ".join(form.changed_data) if form.changed_data else "initial save"
        summary = (
            f"gst_enabled={obj.gst_enabled}, tax_label={obj.tax_label!r}, "
            f"tax_rate_percent={obj.tax_rate_percent}, gstin={obj.gstin!r}, "
            f"invoice_prefix={obj.invoice_prefix!r}"
        )
        TaxInvoiceSettingsAuditLog.objects.create(
            settings_record=obj,
            changed_fields=changed,
            summary=summary,
            changed_by=request.user,
        )


@admin.register(TaxInvoiceSettingsAuditLog)
class TaxInvoiceSettingsAuditLogAdmin(ModelAdmin):
    list_display = ("changed_at", "changed_by", "changed_fields", "summary")
    list_filter = ("changed_at",)
    readonly_fields = ("settings_record", "changed_fields", "summary", "changed_by", "changed_at")

    def has_add_permission(self, request) -> bool:
        return False

    def has_change_permission(self, request, obj=None) -> bool:
        return False

    def has_delete_permission(self, request, obj=None) -> bool:
        return False
