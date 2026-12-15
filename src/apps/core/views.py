from django.db import connection
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import render

from apps.catalog.services import active_categories_queryset, published_products_queryset


def home(request: HttpRequest) -> HttpResponse:
    """Designed creator-gallery homepage with categories and featured published artworks."""
    categories = active_categories_queryset()
    featured_products = published_products_queryset()[:6]
    return render(
        request,
        "core/home.html",
        {
            "categories": categories,
            "featured_products": featured_products,
        },
    )


def health_check(request: HttpRequest) -> JsonResponse:
    """Basic application and database readiness check."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
        cursor.fetchone()
    return JsonResponse({"status": "ok"})
