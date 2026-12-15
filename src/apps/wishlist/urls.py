from django.urls import path

from . import views

app_name = "wishlist"

urlpatterns = [
    path("", views.wishlist_detail_view, name="detail"),
    path("guest-items/", views.guest_wishlist_items_view, name="guest_items"),
    path("toggle/<int:product_id>/", views.wishlist_toggle_view, name="toggle"),
    path("merge/", views.wishlist_merge_view, name="merge"),
]
