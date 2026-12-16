from django.contrib import admin
from django.contrib.admin.views.decorators import staff_member_required
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render

from .services import build_creator_analytics


@staff_member_required
def analytics_dashboard_view(request: HttpRequest) -> HttpResponse:
    """Staff-only operational analytics dashboard rendered inside Django Unfold."""
    period = request.GET.get("period", "30d").strip()
    metrics = build_creator_analytics(period=period)
    context = {
        **admin.site.each_context(request),
        "title": "Creator Analytics",
        "metrics": metrics,
        "periods": [
            ("7d", "7 Days"),
            ("30d", "30 Days"),
            ("90d", "90 Days"),
            ("all", "All"),
        ],
    }
    return render(request, "admin/analytics/dashboard.html", context)
