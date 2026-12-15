from django.contrib import admin
from unfold.admin import ModelAdmin

from .models import OrderPrepItem


@admin.register(OrderPrepItem)
class OrderPrepItemAdmin(ModelAdmin):
    list_display = ("customer", "product", "option", "quantity", "updated_at")
    search_fields = ("customer__user__email", "product__name")
    readonly_fields = ("created_at", "updated_at")
