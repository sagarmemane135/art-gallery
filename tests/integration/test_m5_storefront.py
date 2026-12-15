import tempfile
from decimal import Decimal

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.catalog.media_utils import validate_and_sanitize_image
from apps.catalog.models import Category, Product, ProductImage, ProductOption
from apps.inventory.services import adjust_stock
from tests.unit.test_media_and_inventory import make_test_image_bytes


class M5StorefrontIntegrationTests(TestCase):
    def setUp(self) -> None:
        self.cat_paintings = Category.objects.create(name="Paintings", display_order=1)
        self.cat_prints = Category.objects.create(name="Prints", display_order=2)
        self.cat_inactive = Category.objects.create(name="Hidden Category", is_active=False)

        self.pub_painting = Product.objects.create(
            category=self.cat_paintings,
            name="Emerald Monsoon",
            description="Original acrylic landscape.",
            base_price=Decimal("4800.00"),
            publication_status=Product.PublicationStatus.PUBLISHED,
            is_customisable=True,
        )
        self.frame_option = ProductOption.objects.create(
            product=self.pub_painting,
            label="Frame",
            value="Natural Teak Frame",
            price_adjustment=Decimal("850.00"),
        )
        ProductOption.objects.create(
            product=self.pub_painting,
            label="Frame",
            value="Discontinued Metal",
            price_adjustment=Decimal("500.00"),
            is_active=False,
        )
        adjust_stock(
            product=self.pub_painting,
            new_available_quantity=2,
            reason="Initial stock",
        )

        self.pub_print = Product.objects.create(
            category=self.cat_prints,
            name="Botanical Fern",
            description="Archival art print.",
            base_price=Decimal("1500.00"),
            publication_status=Product.PublicationStatus.PUBLISHED,
            is_customisable=False,
        )
        adjust_stock(
            product=self.pub_print,
            new_available_quantity=0,
            reason="Sold out",
        )

        self.draft_product = Product.objects.create(
            category=self.cat_paintings,
            name="Unfinished Draft",
            description="Work in progress.",
            base_price=Decimal("3000.00"),
            publication_status=Product.PublicationStatus.DRAFT,
        )
        self.archived_product = Product.objects.create(
            category=self.cat_paintings,
            name="Archived Piece",
            description="Old piece.",
            base_price=Decimal("3200.00"),
            publication_status=Product.PublicationStatus.ARCHIVED,
        )
        self.inactive_cat_product = Product.objects.create(
            category=self.cat_inactive,
            name="Hidden Category Artwork",
            description="Should not appear.",
            base_price=Decimal("2200.00"),
            publication_status=Product.PublicationStatus.PUBLISHED,
        )

    def test_homepage_shows_only_published_products_and_active_categories(self) -> None:
        resp = self.client.get(reverse("core:home"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Emerald Monsoon")
        self.assertContains(resp, "Botanical Fern")
        self.assertContains(resp, "Paintings")
        self.assertNotContains(resp, "Unfinished Draft")
        self.assertNotContains(resp, "Archived Piece")
        self.assertNotContains(resp, "Hidden Category")
        self.assertContains(resp, "creator quote")

    def test_gallery_filtering_search_sorting_and_htmx_partial(self) -> None:
        # Full gallery shows only published artworks in active categories
        resp = self.client.get(reverse("catalog:gallery_list"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Emerald Monsoon")
        self.assertContains(resp, "Botanical Fern")
        self.assertNotContains(resp, "Unfinished Draft")
        self.assertNotContains(resp, "Hidden Category Artwork")

        # Category route filters properly; inactive category returns 404
        cat_resp = self.client.get(reverse("catalog:category_detail", args=[self.cat_prints.slug]))
        self.assertEqual(cat_resp.status_code, 200)
        self.assertContains(cat_resp, "Botanical Fern")
        self.assertNotContains(cat_resp, "Emerald Monsoon")

        inactive_cat_resp = self.client.get(
            reverse("catalog:category_detail", args=[self.cat_inactive.slug])
        )
        self.assertEqual(inactive_cat_resp.status_code, 404)

        # Search query + HTMX partial response
        htmx_resp = self.client.get(
            reverse("catalog:gallery_list"),
            data={"q": "Monsoon", "sort": "price_asc"},
            HTTP_HX_REQUEST="true",
        )
        self.assertEqual(htmx_resp.status_code, 200)
        self.assertContains(htmx_resp, "Emerald Monsoon")
        self.assertNotContains(htmx_resp, "Botanical Fern")
        self.assertNotContains(htmx_resp, "<!DOCTYPE html>")

        # Price sort order (low to high puts Botanical Fern before Emerald Monsoon)
        sorted_resp = self.client.get(
            reverse("catalog:gallery_list"),
            data={"sort": "price_asc"},
        )
        content = sorted_resp.content.decode()
        self.assertLess(content.index("Botanical Fern"), content.index("Emerald Monsoon"))

    def test_product_detail_shows_images_active_options_stock_and_hides_unpublished(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            with override_settings(MEDIA_ROOT=tmpdir):
                ProductImage.objects.create(
                    product=self.pub_painting,
                    image=validate_and_sanitize_image(
                        SimpleUploadedFile("art.jpg", make_test_image_bytes("JPEG"))
                    ),
                    alt_text="Emerald Monsoon canvas",
                )
                resp = self.client.get(
                    reverse("catalog:product_detail", args=[self.pub_painting.slug])
                )
                self.assertEqual(resp.status_code, 200)
                self.assertContains(resp, "Emerald Monsoon")
                self.assertContains(resp, "4800.00")
                self.assertContains(resp, "Natural Teak Frame")
                self.assertContains(resp, "850.00")
                self.assertNotContains(resp, "Discontinued Metal")
                self.assertContains(resp, "Only 2 available")
                self.assertContains(resp, "Seller-confirmed final quote")
                self.assertContains(resp, "Emerald Monsoon canvas")

        # Draft, archived, and inactive-category products return 404
        for hidden in (self.draft_product, self.archived_product, self.inactive_cat_product):
            hidden_resp = self.client.get(reverse("catalog:product_detail", args=[hidden.slug]))
            self.assertEqual(hidden_resp.status_code, 404)
