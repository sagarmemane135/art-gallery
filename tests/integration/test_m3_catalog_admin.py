from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import User
from apps.catalog.models import CatalogPriceAuditLog, Category, Product, ProductOption


class M3CatalogAdminIntegrationTests(TestCase):
    def setUp(self) -> None:
        self.creator = User.objects.create_superuser(
            email="creator@example.com",
            password="CreatorPass!2026",
        )
        self.customer = User.objects.create_user(
            email="customer@example.com",
            password="CustomerPass!2026",
            email_verified=True,
        )
        self.category = Category.objects.create(name="Watercolours", description="Handmade paper")

    def test_non_staff_customer_cannot_access_catalog_admin(self) -> None:
        self.client.force_login(self.customer)
        for route in (
            "admin:catalog_category_changelist",
            "admin:catalog_product_changelist",
            "admin:catalog_catalogpriceauditlog_changelist",
        ):
            resp = self.client.get(reverse(route))
            self.assertEqual(resp.status_code, 302)
            self.assertIn("/admin/login/", resp["Location"])

    def test_creator_can_manage_product_inline_options_and_audit_price_changes(self) -> None:
        self.client.force_login(self.creator)

        # Unfold dashboard and catalog changelists render cleanly
        self.assertEqual(self.client.get("/admin/").status_code, 200)
        self.assertEqual(self.client.get(reverse("admin:catalog_product_changelist")).status_code, 200)

        # Create product with one custom frame option inline
        add_url = reverse("admin:catalog_product_add")
        create_resp = self.client.post(
            add_url,
            data={
                "category": self.category.pk,
                "name": "Banyan Dusk",
                "slug": "banyan-dusk",
                "description": "Watercolour on 300gsm cotton paper.",
                "base_price": "3200.00",
                "publication_status": Product.PublicationStatus.DRAFT,
                "is_customisable": "on",
                "images-TOTAL_FORMS": "0",
                "images-INITIAL_FORMS": "0",
                "images-MIN_NUM_FORMS": "0",
                "images-MAX_NUM_FORMS": "1000",
                "options-TOTAL_FORMS": "1",
                "options-INITIAL_FORMS": "0",
                "options-MIN_NUM_FORMS": "0",
                "options-MAX_NUM_FORMS": "1000",
                "options-0-id": "",
                "options-0-product": "",
                "options-0-label": "Frame",
                "options-0-value": "Teak Wood Frame",
                "options-0-price_adjustment": "750.00",
                "options-0-sku": "FRM-TEAK",
                "options-0-is_active": "on",
                "options-0-display_order": "0",
            },
        )
        self.assertEqual(create_resp.status_code, 302)
        product = Product.objects.get(slug="banyan-dusk")
        option = ProductOption.objects.get(product=product)
        self.assertEqual(option.effective_price, Decimal("3950.00"))

        # Edit base_price and option price_adjustment -> both recorded in CatalogPriceAuditLog
        change_url = reverse("admin:catalog_product_change", args=[product.pk])
        edit_resp = self.client.post(
            change_url,
            data={
                "category": self.category.pk,
                "name": "Banyan Dusk",
                "slug": "banyan-dusk",
                "description": "Watercolour on 300gsm cotton paper.",
                "base_price": "3500.00",
                "publication_status": Product.PublicationStatus.DRAFT,
                "is_customisable": "on",
                "images-TOTAL_FORMS": "0",
                "images-INITIAL_FORMS": "0",
                "images-MIN_NUM_FORMS": "0",
                "images-MAX_NUM_FORMS": "1000",
                "options-TOTAL_FORMS": "1",
                "options-INITIAL_FORMS": "1",
                "options-MIN_NUM_FORMS": "0",
                "options-MAX_NUM_FORMS": "1000",
                "options-0-id": str(option.pk),
                "options-0-product": str(product.pk),
                "options-0-label": "Frame",
                "options-0-value": "Teak Wood Frame",
                "options-0-price_adjustment": "900.00",
                "options-0-sku": "FRM-TEAK",
                "options-0-is_active": "on",
                "options-0-display_order": "0",
            },
        )
        self.assertEqual(edit_resp.status_code, 302)

        logs = list(CatalogPriceAuditLog.objects.filter(product=product).order_by("field_changed"))
        self.assertEqual(len(logs), 2)
        self.assertEqual(logs[0].field_changed, CatalogPriceAuditLog.FieldChanged.BASE_PRICE)
        self.assertEqual(logs[0].old_value, Decimal("3200.00"))
        self.assertEqual(logs[0].new_value, Decimal("3500.00"))
        self.assertEqual(logs[0].changed_by, self.creator)

        self.assertEqual(logs[1].field_changed, CatalogPriceAuditLog.FieldChanged.PRICE_ADJUSTMENT)
        self.assertEqual(logs[1].old_value, Decimal("750.00"))
        self.assertEqual(logs[1].new_value, Decimal("900.00"))
        self.assertEqual(logs[1].changed_by, self.creator)

        # Admin action: publish selected product
        action_resp = self.client.post(
            reverse("admin:catalog_product_changelist"),
            data={
                "action": "action_publish",
                "_selected_action": [str(product.pk)],
            },
        )
        self.assertEqual(action_resp.status_code, 302)
        product.refresh_from_db()
        self.assertEqual(product.publication_status, Product.PublicationStatus.PUBLISHED)
