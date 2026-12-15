import io
import tempfile
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from PIL import Image

from apps.accounts.models import User
from apps.catalog.media_utils import validate_and_sanitize_image
from apps.catalog.models import Category, Product, ProductImage
from apps.inventory.models import InventoryItem, StockMovement
from apps.inventory.services import (
    adjust_stock,
    deduct_reserved_stock,
    has_sufficient_stock,
    release_stock,
    reserve_stock,
)


def make_test_image_bytes(
    fmt: str = "JPEG",
    size: tuple[int, int] = (80, 60),
    with_exif: bool = False,
) -> bytes:
    buf = io.BytesIO()
    img = Image.new("RGB", size, color=(34, 197, 94))
    save_kwargs = {"format": fmt}
    if with_exif and fmt == "JPEG":
        exif = img.getexif()
        exif[0x010F] = "TestPhoneCamera"  # Make tag
        save_kwargs["exif"] = exif.tobytes()
    img.save(buf, **save_kwargs)
    return buf.getvalue()


class MediaValidationUnitTests(TestCase):
    def test_valid_jpeg_png_webp_accepted_and_exif_stripped(self) -> None:
        raw_jpeg = make_test_image_bytes("JPEG", with_exif=True)
        # Confirm input actually had EXIF
        with Image.open(io.BytesIO(raw_jpeg)) as before:
            self.assertEqual(before.getexif().get(0x010F), "TestPhoneCamera")

        uploaded = SimpleUploadedFile("phone_photo.jpg", raw_jpeg, content_type="image/jpeg")
        sanitized = validate_and_sanitize_image(uploaded)
        self.assertTrue(sanitized.name.endswith(".jpg"))
        self.assertNotEqual(sanitized.name, "phone_photo.jpg")

        # Confirm EXIF is stripped in output
        with Image.open(io.BytesIO(sanitized.read())) as after:
            self.assertEqual(len(after.getexif()), 0)

        for fmt, ext in (("PNG", ".png"), ("WEBP", ".webp")):
            data = make_test_image_bytes(fmt)
            out = validate_and_sanitize_image(SimpleUploadedFile(f"art{ext}", data))
            self.assertTrue(out.name.endswith(ext))

    def test_fake_image_and_video_rejected(self) -> None:
        fake_jpg = SimpleUploadedFile(
            "malicious.jpg",
            b"<html><script>alert(1)</script></html>",
            content_type="image/jpeg",
        )
        with self.assertRaises(ValidationError):
            validate_and_sanitize_image(fake_jpg)

        fake_mp4 = SimpleUploadedFile(
            "artwork.mp4",
            b"\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00mp42isom",
            content_type="video/mp4",
        )
        with self.assertRaises(ValidationError):
            validate_and_sanitize_image(fake_mp4)

    @override_settings(PRODUCT_IMAGE_MAX_BYTES=100)
    def test_oversized_file_rejected(self) -> None:
        raw = make_test_image_bytes("PNG", size=(200, 200))
        with self.assertRaises(ValidationError):
            validate_and_sanitize_image(SimpleUploadedFile("big.png", raw))

    @override_settings(PRODUCT_IMAGE_MAX_WIDTH=50, PRODUCT_IMAGE_MAX_HEIGHT=50)
    def test_oversized_dimensions_rejected(self) -> None:
        raw = make_test_image_bytes("PNG", size=(100, 40))
        with self.assertRaises(ValidationError):
            validate_and_sanitize_image(SimpleUploadedFile("wide.png", raw))

    def test_single_primary_product_image_invariant(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            with override_settings(MEDIA_ROOT=tmpdir):
                cat = Category.objects.create(name="Prints")
                prod = Product.objects.create(
                    category=cat,
                    name="Botanical Print",
                    description="Limited edition print.",
                    base_price=Decimal("1200.00"),
                )
                img1 = ProductImage.objects.create(
                    product=prod,
                    image=validate_and_sanitize_image(
                        SimpleUploadedFile("a.jpg", make_test_image_bytes("JPEG"))
                    ),
                    alt_text="Front view",
                )
                self.assertTrue(img1.is_primary)

                img2 = ProductImage.objects.create(
                    product=prod,
                    image=validate_and_sanitize_image(
                        SimpleUploadedFile("b.png", make_test_image_bytes("PNG"))
                    ),
                    alt_text="Detail view",
                    is_primary=True,
                )
                img1.refresh_from_db()
                self.assertFalse(img1.is_primary)
                self.assertTrue(img2.is_primary)


class InventoryServiceUnitTests(TestCase):
    def setUp(self) -> None:
        self.creator = User.objects.create_superuser(
            email="creator@example.com",
            password="CreatorPass!2026",
        )
        self.category = Category.objects.create(name="Editions")
        self.product = Product.objects.create(
            category=self.category,
            name="Forest Study",
            description="Limited 3-copy series.",
            base_price=Decimal("2500.00"),
        )

    def test_adjust_reserve_release_and_deduct_lifecycle(self) -> None:
        item = adjust_stock(
            product=self.product,
            new_available_quantity=3,
            reason="Initial edition stock",
            actor=self.creator,
        )
        self.assertEqual(item.available_quantity, 3)
        self.assertEqual(item.reserved_quantity, 0)
        self.assertEqual(item.sellable_quantity, 3)
        self.assertTrue(has_sufficient_stock(self.product, 3))

        # Reserve 2 copies for quote
        item = reserve_stock(
            product=self.product,
            quantity=2,
            reason="Quote Q1 issued",
            actor=self.creator,
            order_reference="ORD-0001",
        )
        self.assertEqual(item.reserved_quantity, 2)
        self.assertEqual(item.sellable_quantity, 1)

        # Cannot oversell remaining sellable stock
        with self.assertRaises(ValidationError):
            reserve_stock(
                product=self.product,
                quantity=2,
                reason="Quote Q2 oversell attempt",
                actor=self.creator,
                order_reference="ORD-0002",
            )

        # Cannot adjust on-hand stock below reserved quantity
        with self.assertRaises(ValidationError):
            adjust_stock(
                product=self.product,
                new_available_quantity=1,
                reason="Invalid drop below reserved",
                actor=self.creator,
            )

        # Release 1 copy when quote revised/rejected
        item = release_stock(
            product=self.product,
            quantity=1,
            reason="Quote revised",
            actor=self.creator,
            order_reference="ORD-0001",
        )
        self.assertEqual(item.reserved_quantity, 1)
        self.assertEqual(item.sellable_quantity, 2)

        # Deduct remaining 1 reserved copy upon verified payment
        item = deduct_reserved_stock(
            product=self.product,
            quantity=1,
            reason="Payment verified",
            actor=self.creator,
            order_reference="ORD-0001",
        )
        self.assertEqual(item.available_quantity, 2)
        self.assertEqual(item.reserved_quantity, 0)
        self.assertEqual(item.sellable_quantity, 2)

        # All 4 valid movements audited
        movements = list(StockMovement.objects.filter(inventory_item=item).order_by("id"))
        self.assertEqual(len(movements), 4)
        self.assertEqual(
            [m.movement_type for m in movements],
            [
                StockMovement.MovementType.MANUAL_ADJUSTMENT,
                StockMovement.MovementType.RESERVE,
                StockMovement.MovementType.RELEASE,
                StockMovement.MovementType.DEDUCT,
            ],
        )
