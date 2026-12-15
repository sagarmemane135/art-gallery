import io
import tempfile
from decimal import Decimal

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from apps.accounts.models import CustomerProfile, User
from apps.catalog.models import Category, Product, ProductOption
from apps.orders.models import CustomisationRequest
from tests.unit.test_media_and_inventory import make_test_image_bytes


class M7CustomisationRequestTests(TestCase):
    def setUp(self) -> None:
        self.creator = User.objects.create_superuser(
            email="creator@example.com",
            password="CreatorPass!2026",
        )
        self.alice = User.objects.create_user(
            email="alice@example.com",
            password="GalleryPass!2026",
            email_verified=True,
        )
        self.alice_profile = CustomerProfile.objects.create(user=self.alice, display_name="Alice")
        self.bob = User.objects.create_user(
            email="bob@example.com",
            password="GalleryPass!2026",
            email_verified=True,
        )
        self.bob_profile = CustomerProfile.objects.create(user=self.bob, display_name="Bob")

        self.category = Category.objects.create(name="Paintings")
        self.customisable_product = Product.objects.create(
            category=self.category,
            name="Lotus Pond",
            description="Hand-painted botanical canvas.",
            base_price=Decimal("4200.00"),
            publication_status=Product.PublicationStatus.PUBLISHED,
            is_customisable=True,
        )
        self.frame_opt = ProductOption.objects.create(
            product=self.customisable_product,
            label="Frame",
            value="Walnut Frame",
            price_adjustment=Decimal("900.00"),
        )
        self.non_customisable_product = Product.objects.create(
            category=self.category,
            name="Fixed Edition Print",
            description="Standard print.",
            base_price=Decimal("1500.00"),
            publication_status=Product.PublicationStatus.PUBLISHED,
            is_customisable=False,
        )
        self.draft_product = Product.objects.create(
            category=self.category,
            name="Hidden Draft",
            description="Draft.",
            base_price=Decimal("3000.00"),
            publication_status=Product.PublicationStatus.DRAFT,
            is_customisable=True,
        )

    def test_guest_redirected_from_customisation_views(self) -> None:
        self.assertEqual(
            self.client.get(reverse("orders:customisation_list")).status_code,
            302,
        )
        self.assertEqual(
            self.client.get(
                reverse("orders:customisation_create", args=[self.customisable_product.slug])
            ).status_code,
            302,
        )

    def test_non_customisable_and_draft_products_blocked(self) -> None:
        self.client.force_login(self.alice)
        non_cust_resp = self.client.get(
            reverse("orders:customisation_create", args=[self.non_customisable_product.slug])
        )
        self.assertRedirects(
            non_cust_resp,
            reverse("catalog:product_detail", args=[self.non_customisable_product.slug]),
        )
        draft_resp = self.client.get(
            reverse("orders:customisation_create", args=[self.draft_product.slug])
        )
        self.assertEqual(draft_resp.status_code, 404)

    def test_submit_with_reference_image_exif_stripped_and_protected_idor_access(self) -> None:
        self.client.force_login(self.alice)
        create_url = reverse("orders:customisation_create", args=[self.customisable_product.slug])

        with tempfile.TemporaryDirectory() as tmpdir:
            with override_settings(MEDIA_ROOT=tmpdir):
                # Reject fake image / video upload
                bad_file = SimpleUploadedFile("clip.mp4", b"not-an-image", content_type="video/mp4")
                bad_resp = self.client.post(
                    create_url,
                    data={
                        "option": str(self.frame_opt.pk),
                        "description": "Please match the soft olive tones from my living room wall.",
                        "reference_image": bad_file,
                    },
                )
                self.assertEqual(bad_resp.status_code, 200)
                self.assertEqual(CustomisationRequest.objects.count(), 0)

                # Accept valid JPEG with EXIF -> strips EXIF and saves under customisations/
                good_file = SimpleUploadedFile(
                    "wall_photo.jpg",
                    make_test_image_bytes("JPEG", with_exif=True),
                    content_type="image/jpeg",
                )
                ok_resp = self.client.post(
                    create_url,
                    data={
                        "option": str(self.frame_opt.pk),
                        "description": "Please match the soft olive tones from my living room wall.",
                        "reference_image": good_file,
                    },
                )
                req = CustomisationRequest.objects.get(customer=self.alice_profile)
                self.assertRedirects(ok_resp, reverse("orders:customisation_detail", args=[req.pk]))
                self.assertEqual(req.status, CustomisationRequest.Status.SUBMITTED)
                self.assertTrue(req.reference_image.name.startswith("customisations/"))
                self.assertNotIn("wall_photo", req.reference_image.name)

                # Verify EXIF stripped on disk
                with req.reference_image.open("rb") as fh:
                    with Image.open(io.BytesIO(fh.read())) as saved_img:
                        self.assertEqual(len(saved_img.getexif()), 0)

                # Owner can view detail and protected attachment
                self.assertEqual(
                    self.client.get(reverse("orders:customisation_detail", args=[req.pk])).status_code,
                    200,
                )
                att_resp = self.client.get(
                    reverse("orders:customisation_attachment", args=[req.pk])
                )
                self.assertEqual(att_resp.status_code, 200)
                att_resp.close()

                # IDOR protection: Bob gets 404 for Alice's request AND attachment
                self.client.force_login(self.bob)
                self.assertEqual(
                    self.client.get(reverse("orders:customisation_detail", args=[req.pk])).status_code,
                    404,
                )
                self.assertEqual(
                    self.client.get(
                        reverse("orders:customisation_attachment", args=[req.pk])
                    ).status_code,
                    404,
                )

                # Creator (staff) CAN view protected attachment and review in Unfold admin
                self.client.force_login(self.creator)
                creator_att = self.client.get(
                    reverse("orders:customisation_attachment", args=[req.pk])
                )
                self.assertEqual(creator_att.status_code, 200)
                creator_att.close()

                admin_change = reverse("admin:orders_customisationrequest_change", args=[req.pk])
                review_resp = self.client.post(
                    admin_change,
                    data={
                        "status": CustomisationRequest.Status.ACCEPTED,
                        "creator_response": "Olive palette looks great — will reflect in final quote.",
                    },
                )
                self.assertEqual(review_resp.status_code, 302)
                req.refresh_from_db()
                self.assertEqual(req.status, CustomisationRequest.Status.ACCEPTED)
                self.assertEqual(req.reviewed_by, self.creator)
                self.assertIsNotNone(req.reviewed_at)
