from django.contrib import admin
from unfold.admin import ModelAdmin

from .models import NotificationLog


@admin.register(NotificationLog)
class NotificationLogAdmin(ModelAdmin):
    list_display = (
        "created_at",
        "order_reference",
        "event_type",
        "channel",
        "recipient_masked",
        "status",
    )
    list_filter = ("status", "event_type", "channel", "created_at")
    search_fields = ("order_reference", "recipient_masked", "error_message")
    readonly_fields = (
        "event_type",
        "channel",
        "order_reference",
        "recipient_masked",
        "status",
        "error_message",
        "created_at",
    )

    def has_add_permission(self, request) -> bool:
        return False

    def has_change_permission(self, request, obj=None) -> bool:
        return False

    def has_delete_permission(self, request, obj=None) -> bool:
        return False
