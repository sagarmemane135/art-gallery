from django.urls import path

from . import views

app_name = "orders"

urlpatterns = [
    path("", views.order_list_view, name="order_list"),
    path("submit/", views.order_submit_view, name="order_submit"),
    path("prepare/", views.order_prep_list_view, name="prep_list"),
    path("prepare/add/", views.order_prep_add_view, name="prep_add"),
    path("prepare/<int:item_id>/update/", views.order_prep_update_view, name="prep_update"),
    path("prepare/<int:item_id>/remove/", views.order_prep_remove_view, name="prep_remove"),
    path("customisations/", views.customisation_list_view, name="customisation_list"),
    path("customisations/new/<slug:slug>/", views.customisation_create_view, name="customisation_create"),
    path("customisations/<int:request_id>/", views.customisation_detail_view, name="customisation_detail"),
    path("customisations/<int:request_id>/reply/", views.customisation_reply_view, name="customisation_reply"),
    path(
        "customisations/<int:request_id>/messages/<int:message_id>/attachment/",
        views.customisation_message_attachment_view,
        name="customisation_message_attachment",
    ),
    path(
        "customisations/<int:request_id>/attachment/",
        views.customisation_attachment_view,
        name="customisation_attachment",
    ),
    path("<str:order_reference>/", views.order_detail_view, name="order_detail"),
    path("<str:order_reference>/invoice/", views.order_invoice_view, name="order_invoice"),
    path(
        "<str:order_reference>/quotes/<int:quote_id>/approve/",
        views.quote_approve_view,
        name="quote_approve",
    ),
    path(
        "<str:order_reference>/quotes/<int:quote_id>/reject/",
        views.quote_reject_view,
        name="quote_reject",
    ),
]
