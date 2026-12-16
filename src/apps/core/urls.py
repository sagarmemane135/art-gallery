from django.urls import path

from . import views

app_name = "core"

urlpatterns = [
    path("", views.home, name="home"),
    path("health/", views.health_check, name="health"),
    path("manifest.webmanifest", views.pwa_manifest, name="manifest"),
    path("admin-manifest.webmanifest", views.pwa_admin_manifest, name="admin_manifest"),
    path("sw.js", views.pwa_service_worker, name="service_worker"),
    path("offline/", views.pwa_offline, name="offline"),
]
