from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.test import TestCase

from apps.accounts.models import User
from apps.catalog.models import CatalogPriceAuditLog, Category, Product, ProductOption
from apps.catalog.services import (
    archive_product,
    calculate_effective_price,
    publish_product,
    unpublish_product,
    update_product_base_price,
)


class CatalogUnitTests(TestCase):
    def setUp(self) -> None:
        self.creator = User.objects.create_superuser(
            email="creator@example.com",
            password="CreatorPass!2026",
        )
        self.category = Category.objects.create(name="Paintings", description="Original paintings")
        self.product = Product.objects.create(
            category=self.category,
            name="Monsoon Courtyard",
            description="Acrylic on canvas.",
            base_price=Decimal("4500.00"),
        )

    def test_product_without_options_uses_base_price(self) -> None:
        self.assertEqual(self.product.options.count(), 0)
        self.assertEqual(calculate_effective_price(self.product), Decimal("4500.00"))

    def test_custom_frame_option_adds_adjustment_on_top_of_base_price(self) -> None:
        frame = ProductOption.objects.create(
            product=self.product,
            label="Frame",
            value="Natural Teak Frame",
            price_adjustment=Decimal("950.00"),
        )
        self.assertEqual(frame.effective_price, Decimal("5450.00"))
        self.assertEqual(calculate_effective_price(self.product, frame), Decimal("5450.00"))

    def test_mismatched_or_inactive_option_rejected(self) -> None:
        other_product = Product.objects.create(
            category=self.category,
            name="River Sketch",
            description="Ink on paper.",
            base_price=Decimal("1800.00"),
        )
        other_option = ProductOption.objects.create(
            product=other_product,
            label="Frame",
            value="Black Wood",
            price_adjustment=Decimal("400.00"),
        )
        with self.assertRaises(ValidationError):
            calculate_effective_price(self.product, other_option)

        inactive_option = ProductOption.objects.create(
            product=self.product,
            label="Frame",
            value="Discontinued Gold",
            price_adjustment=Decimal("1200.00"),
            is_active=False,
        )
        with self.assertRaises(ValidationError):
            calculate_effective_price(self.product, inactive_option)

    def test_negative_prices_fail_validation(self) -> None:
        bad_product = Product(
            category=self.category,
            name="Bad Price",
            description="Invalid",
            base_price=Decimal("-10.00"),
        )
        with self.assertRaises(ValidationError):
            bad_product.full_clean()

        bad_option = ProductOption(
            product=self.product,
            label="Frame",
            value="Invalid Frame",
            price_adjustment=Decimal("-50.00"),
        )
        with self.assertRaises(ValidationError):
            bad_option.full_clean()

    def test_duplicate_option_label_value_for_same_product_blocked(self) -> None:
        ProductOption.objects.create(
            product=self.product,
            label="Frame",
            value="Teak",
            price_adjustment=Decimal("800.00"),
        )
        with self.assertRaises(IntegrityError):
            ProductOption.objects.create(
                product=self.product,
                label="Frame",
                value="Teak",
                price_adjustment=Decimal("900.00"),
            )

    def test_publication_lifecycle_and_inactive_category_guard(self) -> None:
        self.assertFalse(self.product.is_published)
        publish_product(self.product)
        self.assertTrue(self.product.is_published)

        unpublish_product(self.product)
        self.assertFalse(self.product.is_published)

        archive_product(self.product)
        self.assertEqual(self.product.publication_status, Product.PublicationStatus.ARCHIVED)

        inactive_cat = Category.objects.create(name="Hidden", is_active=False)
        hidden_prod = Product.objects.create(
            category=inactive_cat,
            name="Draft Piece",
            description="Not ready",
            base_price=Decimal("1000.00"),
        )
        with self.assertRaises(ValidationError):
            publish_product(hidden_prod)

    def test_price_update_writes_audit_log(self) -> None:
        update_product_base_price(
            product=self.product,
            new_price=Decimal("5000.00"),
            changed_by=self.creator,
        )
        log = CatalogPriceAuditLog.objects.get(product=self.product)
        self.assertEqual(log.field_changed, CatalogPriceAuditLog.FieldChanged.BASE_PRICE)
        self.assertEqual(log.old_value, Decimal("4500.00"))
        self.assertEqual(log.new_value, Decimal("5000.00"))
        self.assertEqual(log.changed_by, self.creator)
