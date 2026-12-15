from django.urls import path

from . import views

app_name = "orders"

urlpatterns = [
    path("prepare/", views.order_prep_list_view, name="prep_list"),
    path("prepare/add/", views.order_prep_add_view, name="prep_add"),
    path("prepare/<int:item_id>/update/", views.order_prep_update_view, name="prep_update"),
    path("prepare/<int:item_id>/remove/", views.order_prep_remove_view, name="prep_remove"),
]
