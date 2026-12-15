from django.db import connection
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import render


def home(request: HttpRequest) -> HttpResponse:
    """Minimal storefront landing placeholder for M1 foundation."""
    return render(request, "core/home.html")


def health_check(request: HttpRequest) -> JsonResponse:
    """Basic application and database readiness check."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
        cursor.fetchone()
    return JsonResponse({"status": "ok"})
