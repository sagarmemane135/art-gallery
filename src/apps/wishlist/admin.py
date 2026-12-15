from django.contrib import admin
from unfold.admin import ModelAdmin

from .models import WishlistItem


@admin.register(WishlistItem)
class WishlistItemAdmin(ModelAdmin):
    list_display = ("customer", "product", "created_at")
    search_fields = ("customer__user__email", "product__name")
    readonly_fields = ("created_at",)
