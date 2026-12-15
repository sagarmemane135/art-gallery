from django.urls import path

from . import views

app_name = "catalog"

urlpatterns = [
    path("", views.gallery_list_view, name="gallery_list"),
    path("category/<slug:category_slug>/", views.gallery_list_view, name="category_detail"),
    path("artwork/<slug:slug>/", views.product_detail_view, name="product_detail"),
]
