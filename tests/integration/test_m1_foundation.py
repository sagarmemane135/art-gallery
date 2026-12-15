import importlib
import io
import os
import sys
from unittest import mock

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.test import TestCase
from django.urls import reverse
from PIL import Image


class M1FoundationTests(TestCase):
    """Baseline tests for Milestone M1 (Django foundation, Unfold, SQLite, security config)."""

    def test_health_endpoint_returns_ok(self) -> None:
        response = self.client.get(reverse("core:health"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_home_page_renders_base_layout(self) -> None:
        response = self.client.get(reverse("core:home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Art Gallery")
        self.assertContains(response, "js/htmx.min.js")
        self.assertContains(response, "js/alpine.min.js")

    def test_admin_requires_authentication(self) -> None:
        response = self.client.get("/admin/")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/admin/login/", response["Location"])

    def test_admin_login_renders_with_unfold(self) -> None:
        response = self.client.get("/admin/login/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Art Gallery")
        self.assertContains(response, "unfold")

    def test_sqlite_and_local_media_configured(self) -> None:
        self.assertEqual(
            settings.DATABASES["default"]["ENGINE"],
            "django.db.backends.sqlite3",
        )
        self.assertEqual(settings.MEDIA_URL, "/media/")
        self.assertTrue(str(settings.MEDIA_ROOT).endswith("media"))

    def test_pillow_validates_in_memory_image(self) -> None:
        buffer = io.BytesIO()
        Image.new("RGB", (32, 32), color=(34, 197, 94)).save(buffer, format="PNG")
        buffer.seek(0)
        with Image.open(buffer) as img:
            img.verify()
            self.assertEqual(img.format, "PNG")
            self.assertEqual(img.size, (32, 32))


class ProductionSettingsSecurityTests(TestCase):
    """Verify production settings fail fast on missing secrets/hosts and enforce secure flags."""

    def _reload_prod_settings(self, env_overrides: dict[str, str]):
        module_name = "config.settings.prod"
        sys.modules.pop(module_name, None)
        with mock.patch.dict(os.environ, env_overrides, clear=False):
            return importlib.import_module(module_name)

    def tearDown(self) -> None:
        sys.modules.pop("config.settings.prod", None)
        super().tearDown()

    def test_prod_rejects_missing_or_placeholder_secret_key(self) -> None:
        with self.assertRaises(ImproperlyConfigured):
            self._reload_prod_settings(
                {
                    "DJANGO_SECRET_KEY": "replace-with-a-long-random-secret-key",
                    "DJANGO_ALLOWED_HOSTS": "gallery.example.com",
                }
            )

    def test_prod_rejects_empty_allowed_hosts(self) -> None:
        with self.assertRaises(ImproperlyConfigured):
            self._reload_prod_settings(
                {
                    "DJANGO_SECRET_KEY": "super-secret-production-key-value-1234567890",
                    "DJANGO_ALLOWED_HOSTS": "",
                }
            )

    def test_prod_enforces_debug_false_and_secure_cookies(self) -> None:
        prod = self._reload_prod_settings(
            {
                "DJANGO_SECRET_KEY": "super-secret-production-key-value-1234567890",
                "DJANGO_ALLOWED_HOSTS": "gallery.example.com",
                "DJANGO_CSRF_TRUSTED_ORIGINS": "https://gallery.example.com",
            }
        )
        self.assertFalse(prod.DEBUG)
        self.assertTrue(prod.SESSION_COOKIE_SECURE)
        self.assertTrue(prod.CSRF_COOKIE_SECURE)
        self.assertTrue(prod.SECURE_SSL_REDIRECT)
        self.assertEqual(prod.ALLOWED_HOSTS, ["gallery.example.com"])
