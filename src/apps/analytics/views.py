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
            ("7d", "Last 7 days"),
            ("30d", "Last 30 days"),
            ("90d", "Last 90 days"),
            ("all", "All time"),
        ],
    }
    return render(request, "admin/analytics/dashboard.html", context)
