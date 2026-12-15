from django.urls import path

from . import views

app_name = "payments"

urlpatterns = [
    path("submit/<str:order_reference>/", views.payment_submit_view, name="submit"),
    path("submissions/<int:submission_id>/evidence/", views.payment_evidence_view, name="evidence"),
]
