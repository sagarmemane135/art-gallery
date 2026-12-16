import tempfile
from decimal import Decimal

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.accounts.models import User
from apps.catalog.models import Category, Product, ProductImage
from apps.inventory.models import InventoryItem, StockMovement
from tests.unit.test_media_and_inventory import make_test_image_bytes


class M4ImagesAndInventoryAdminTests(TestCase):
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
        self.category = Category.objects.create(name="Canvas Art")
        self.product = Product.objects.create(
            category=self.category,
            name="Verdant Dawn",
            description="Oil on canvas.",
            base_price=Decimal("5200.00"),
        )

    def test_non_staff_cannot_access_inventory_admin(self) -> None:
        self.client.force_login(self.customer)
        for route in (
            "admin:inventory_inventoryitem_changelist",
            "admin:inventory_stockmovement_changelist",
        ):
            resp = self.client.get(reverse(route))
            self.assertEqual(resp.status_code, 302)
            self.assertIn("/admin/login/", resp["Location"])

    def test_creator_uploads_image_inline_with_mobile_accept_and_rejects_invalid_file(self) -> None:
        self.client.force_login(self.creator)
        change_url = reverse("admin:catalog_product_change", args=[self.product.pk])

        # Verify mobile camera/gallery accept attribute is present
        get_resp = self.client.get(change_url)
        self.assertEqual(get_resp.status_code, 200)
        self.assertContains(get_resp, 'accept="image/*"')

        with tempfile.TemporaryDirectory() as tmpdir:
            with override_settings(MEDIA_ROOT=tmpdir):
                # Reject fake image upload
                bad_file = SimpleUploadedFile("fake.jpg", b"not-an-image", content_type="image/jpeg")
                bad_resp = self.client.post(
                    change_url,
                    data={
                        "category": self.category.pk,
                        "name": self.product.name,
                        "slug": self.product.slug,
                        "description": self.product.description,
                        "base_price": "5200.00",
                        "publication_status": self.product.publication_status,
                        "is_customisable": "on",
                        "images-TOTAL_FORMS": "1",
                        "images-INITIAL_FORMS": "0",
                        "images-MIN_NUM_FORMS": "0",
                        "images-MAX_NUM_FORMS": "1000",
                        "images-0-id": "",
                        "images-0-product": str(self.product.pk),
                        "images-0-image": bad_file,
                        "images-0-alt_text": "Bad file",
                        "images-0-display_order": "0",
                        "options-TOTAL_FORMS": "0",
                        "options-INITIAL_FORMS": "0",
                        "options-MIN_NUM_FORMS": "0",
                        "options-MAX_NUM_FORMS": "1000",
                    },
                )
                self.assertEqual(bad_resp.status_code, 200)
                self.assertEqual(ProductImage.objects.filter(product=self.product).count(), 0)

                # Accept valid JPEG upload
                good_file = SimpleUploadedFile(
                    "camera_capture.jpg",
                    make_test_image_bytes("JPEG", with_exif=True),
                    content_type="image/jpeg",
                )
                ok_resp = self.client.post(
                    change_url,
                    data={
                        "category": self.category.pk,
                        "name": self.product.name,
                        "slug": self.product.slug,
                        "description": self.product.description,
                        "base_price": "5200.00",
                        "publication_status": self.product.publication_status,
                        "is_customisable": "on",
                        "images-TOTAL_FORMS": "1",
                        "images-INITIAL_FORMS": "0",
                        "images-MIN_NUM_FORMS": "0",
                        "images-MAX_NUM_FORMS": "1000",
                        "images-0-id": "",
                        "images-0-product": str(self.product.pk),
                        "images-0-image": good_file,
                        "images-0-alt_text": "Verdant Dawn front view",
                        "images-0-display_order": "0",
                        "options-TOTAL_FORMS": "0",
                        "options-INITIAL_FORMS": "0",
                        "options-MIN_NUM_FORMS": "0",
                        "options-MAX_NUM_FORMS": "1000",
                    },
                )
                self.assertEqual(ok_resp.status_code, 302)
                saved_img = ProductImage.objects.get(product=self.product)
                self.assertTrue(saved_img.is_primary)
                self.assertTrue(saved_img.image.name.startswith("products/"))
                self.assertNotIn("camera_capture", saved_img.image.name)

    def test_creator_manages_stock_in_unfold_admin_with_audit_trail(self) -> None:
        self.client.force_login(self.creator)

        add_resp = self.client.post(
            reverse("admin:inventory_inventoryitem_add"),
            data={
                "product": self.product.pk,
                "available_quantity": "5",
                "adjustment_reason": "Opening studio stock",
            },
        )
        self.assertEqual(add_resp.status_code, 302)
        item = InventoryItem.objects.get(product=self.product)
        self.assertEqual(item.available_quantity, 5)
        self.assertEqual(StockMovement.objects.filter(inventory_item=item).count(), 1)

        # Updating quantity without reason is blocked
        change_url = reverse("admin:inventory_inventoryitem_change", args=[item.pk])
        missing_reason_resp = self.client.post(
            change_url,
            data={
                "product": self.product.pk,
                "available_quantity": "7",
                "adjustment_reason": "",
            },
        )
        self.assertEqual(missing_reason_resp.status_code, 200)
        self.assertContains(missing_reason_resp, "Please enter a reason")

        # Updating quantity with reason succeeds and records StockMovement
        ok_resp = self.client.post(
            change_url,
            data={
                "product": self.product.pk,
                "available_quantity": "7",
                "adjustment_reason": "Printed 2 more copies",
            },
        )
        self.assertEqual(ok_resp.status_code, 302)
        item.refresh_from_db()
        self.assertEqual(item.available_quantity, 7)
        latest = StockMovement.objects.filter(inventory_item=item).first()
        self.assertEqual(latest.quantity_delta, 2)
        self.assertEqual(latest.created_by, self.creator)

    def test_product_admin_renders_existing_image_preview_and_fieldsets(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            with override_settings(MEDIA_ROOT=tmpdir):
                uploaded = SimpleUploadedFile(
                    "leaf-preview.png",
                    make_test_image_bytes(fmt="PNG"),
                    content_type="image/png",
                )
                img = ProductImage.objects.create(
                    product=self.product,
                    image=uploaded,
                    alt_text="Leaf Preview",
                    is_primary=True,
                )
                self.client.force_login(self.creator)

                change_resp = self.client.get(reverse("admin:catalog_product_change", args=[self.product.pk]))
                self.assertEqual(change_resp.status_code, 200)
                self.assertContains(change_resp, "Artwork Details")
                self.assertContains(change_resp, "Pricing &amp; Customisation")
                self.assertContains(change_resp, "Publication &amp; Timestamps")
                self.assertContains(change_resp, 'class="ag-img-preview"')
                self.assertContains(change_resp, img.image.url)

                list_resp = self.client.get(reverse("admin:catalog_product_changelist"))
                self.assertEqual(list_resp.status_code, 200)
                self.assertContains(list_resp, 'class="ag-list-thumb"')
                self.assertContains(list_resp, img.image.url)

                InventoryItem.objects.create(product=self.product, available_quantity=4)
                inv_resp = self.client.get(reverse("admin:inventory_inventoryitem_changelist"))
                self.assertEqual(inv_resp.status_code, 200)
                self.assertContains(inv_resp, 'class="ag-inline-thumb"')
                self.assertContains(inv_resp, img.image.url)
