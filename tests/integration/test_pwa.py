from pathlib import Path

from django.conf import settings
from django.test import TestCase
from django.urls import reverse
from PIL import Image

from apps.store_settings.models import StoreProfileSettings


class PwaInstallabilityTests(TestCase):
    def test_manifest_endpoint_returns_valid_manifest_with_store_name(self):
        profile = StoreProfileSettings.get_solo()
        profile.store_name = "Viridis Studio"
        profile.save()

        resp = self.client.get(reverse("core:manifest"))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp["Content-Type"], "application/manifest+json")
        data = resp.json()
        self.assertEqual(data["name"], "Viridis Studio")
        self.assertEqual(data["display"], "standalone")
        self.assertEqual(data["start_url"], "/")
        self.assertEqual(len(data["icons"]), 2)
        shortcut_urls = [item["url"] for item in data["shortcuts"]]
        self.assertIn("/admin/", shortcut_urls)
        self.assertIn("/gallery/", shortcut_urls)

    def test_admin_manifest_starts_at_admin_with_seller_shortcuts(self):
        profile = StoreProfileSettings.get_solo()
        profile.store_name = "Viridis Studio"
        profile.save()

        resp = self.client.get(reverse("core:admin_manifest"))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp["Content-Type"], "application/manifest+json")
        data = resp.json()
        self.assertEqual(data["id"], "/admin/")
        self.assertEqual(data["start_url"], "/admin/")
        self.assertEqual(data["name"], "Viridis Studio Admin")
        self.assertEqual(data["display"], "standalone")
        shortcut_urls = [item["url"] for item in data["shortcuts"]]
        self.assertIn("/admin/orders/order/", shortcut_urls)
        self.assertIn("/admin/catalog/product/add/", shortcut_urls)
        self.assertIn("/admin/analytics/", shortcut_urls)

    def test_service_worker_headers_and_private_route_exclusions(self):
        resp = self.client.get(reverse("core:service_worker"))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp["Content-Type"], "application/javascript")
        self.assertEqual(resp["Cache-Control"], "no-cache")
        self.assertEqual(resp["Service-Worker-Allowed"], "/")
        body = resp.content.decode("utf-8")
        for protected_prefix in ["/admin/", "/accounts/", "/orders/", "/payments/", "/wishlist/", "/media/"]:
            self.assertIn(protected_prefix, body)

    def test_offline_fallback_page_renders(self):
        resp = self.client.get(reverse("core:offline"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "You are currently offline")

    def test_storefront_and_admin_include_pwa_meta_tags(self):
        expected_manifests = {
            reverse("core:home"): "/manifest.webmanifest",
            reverse("admin:login"): "/admin-manifest.webmanifest",
        }
        for url, manifest_href in expected_manifests.items():
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 200, f"Failed for {url}")
            self.assertContains(resp, 'rel="manifest"')
            self.assertContains(resp, manifest_href)
            self.assertContains(resp, "apple-touch-icon.png")
            self.assertTrue(
                b"serviceWorker" in resp.content or b"pwa-register.js" in resp.content,
                f"Service worker registration missing on {url}",
            )

    def test_admin_login_has_mobile_ux_ergonomics(self):
        resp = self.client.get(reverse("admin:login"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'type="email"')
        self.assertContains(resp, 'inputmode="email"')
        self.assertContains(resp, "showPw")
        self.assertContains(resp, "Sign in to Admin")
        self.assertContains(resp, "admin-mobile.css")
        self.assertContains(resp, "admin-mobile.js")

    def test_studio_admin_dashboard_renders_kpis_and_mobile_creator_bar(self):
        from apps.accounts.models import User

        creator = User.objects.create_superuser(email="studio@example.com", password="StudioPass!2026")
        self.client.force_login(creator)
        resp = self.client.get(reverse("admin:index"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Studio Overview")
        self.assertContains(resp, "Pending Quotes")
        self.assertContains(resp, "Payments to Verify")
        self.assertContains(resp, "ag-admin-bottom-nav")

    def test_pwa_icon_files_exist_with_expected_dimensions(self):
        icons_dir = Path(settings.BASE_DIR) / "static" / "icons"
        expected = {
            "icon-192.png": (192, 192),
            "icon-512.png": (512, 512),
            "apple-touch-icon.png": (180, 180),
        }
        for filename, dims in expected.items():
            path = icons_dir / filename
            self.assertTrue(path.exists(), f"Missing icon {path}")
            with Image.open(path) as img:
                self.assertEqual(img.format, "PNG")
                self.assertEqual(img.size, dims)
