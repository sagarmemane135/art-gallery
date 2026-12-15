import json
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import CustomerProfile, User
from apps.catalog.models import Category, Product, ProductOption
from apps.inventory.services import adjust_stock
from apps.orders.models import OrderPrepItem
from apps.orders.services import add_to_order_prep, get_order_prep_summary
from apps.wishlist.models import WishlistItem


class M6WishlistAndOrderPrepTests(TestCase):
    def setUp(self) -> None:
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
        self.artwork = Product.objects.create(
            category=self.category,
            name="Green Valley",
            description="Acrylic on canvas.",
            base_price=Decimal("4000.00"),
            publication_status=Product.PublicationStatus.PUBLISHED,
        )
        self.frame_opt = ProductOption.objects.create(
            product=self.artwork,
            label="Frame",
            value="Teak Frame",
            price_adjustment=Decimal("750.00"),
        )
        adjust_stock(product=self.artwork, new_available_quantity=2, reason="Studio stock")

        self.draft_artwork = Product.objects.create(
            category=self.category,
            name="Secret Draft",
            description="Not published.",
            base_price=Decimal("2000.00"),
            publication_status=Product.PublicationStatus.DRAFT,
        )
        adjust_stock(product=self.draft_artwork, new_available_quantity=5, reason="Draft stock")

    def test_guest_local_wishlist_works_and_order_prep_requires_login(self) -> None:
        # Guest can access /wishlist/ and /wishlist/guest-items/
        wl_resp = self.client.get(reverse("wishlist:detail"))
        self.assertEqual(wl_resp.status_code, 200)
        self.assertContains(wl_resp, "Saved locally in this browser")

        guest_cards = self.client.get(
            reverse("wishlist:guest_items"),
            data={"ids": f"{self.artwork.pk},{self.draft_artwork.pk},invalid"},
        )
        self.assertEqual(guest_cards.status_code, 200)
        self.assertContains(guest_cards, "Green Valley")
        self.assertNotContains(guest_cards, "Secret Draft")

        # Artwork detail directs guest to sign in instead of ordering
        detail_resp = self.client.get(reverse("catalog:product_detail", args=[self.artwork.slug]))
        self.assertContains(detail_resp, "Sign in to prepare order request")
        self.assertNotContains(detail_resp, "Add to Order Request")

        # Guest blocked from order preparation and authenticated wishlist endpoints
        self.assertEqual(self.client.get(reverse("orders:prep_list")).status_code, 302)
        self.assertEqual(
            self.client.post(reverse("orders:prep_add"), data={"product_id": self.artwork.pk}).status_code,
            302,
        )
        self.assertEqual(
            self.client.post(reverse("wishlist:toggle", args=[self.artwork.pk])).status_code,
            302,
        )
        self.assertEqual(self.client.post(reverse("wishlist:merge")).status_code, 302)

    def test_authenticated_wishlist_toggle_htmx_and_guest_merge(self) -> None:
        self.client.force_login(self.alice)

        # HTMX toggle adds item
        add_resp = self.client.post(
            reverse("wishlist:toggle", args=[self.artwork.pk]),
            HTTP_HX_REQUEST="true",
        )
        self.assertEqual(add_resp.status_code, 200)
        self.assertContains(add_resp, "Saved in Wishlist")
        self.assertTrue(WishlistItem.objects.filter(customer=self.alice_profile, product=self.artwork).exists())

        # HTMX toggle removes item
        rem_resp = self.client.post(
            reverse("wishlist:toggle", args=[self.artwork.pk]),
            HTTP_HX_REQUEST="true",
        )
        self.assertEqual(rem_resp.status_code, 200)
        self.assertContains(rem_resp, "Save to Wishlist")
        self.assertFalse(WishlistItem.objects.filter(customer=self.alice_profile, product=self.artwork).exists())

        # Merge guest wishlist ignores drafts and merges published artwork
        merge_resp = self.client.post(
            reverse("wishlist:merge"),
            data=json.dumps({"product_ids": [self.artwork.pk, self.draft_artwork.pk, 99999]}),
            content_type="application/json",
        )
        self.assertEqual(merge_resp.status_code, 200)
        self.assertEqual(merge_resp.json(), {"merged": 1})
        self.assertTrue(WishlistItem.objects.filter(customer=self.alice_profile, product=self.artwork).exists())
        self.assertFalse(WishlistItem.objects.filter(customer=self.alice_profile, product=self.draft_artwork).exists())

    def test_order_prep_crud_stock_validation_and_idor_protection(self) -> None:
        self.client.force_login(self.alice)

        # Add 1 copy without frame + 1 copy with frame (total = 2, matches stock of 2)
        r1 = self.client.post(
            reverse("orders:prep_add"),
            data={"product_id": self.artwork.pk, "option_id": "", "quantity": "1"},
        )
        self.assertRedirects(r1, reverse("orders:prep_list"))

        r2 = self.client.post(
            reverse("orders:prep_add"),
            data={"product_id": self.artwork.pk, "option_id": str(self.frame_opt.pk), "quantity": "1"},
        )
        self.assertRedirects(r2, reverse("orders:prep_list"))

        items, subtotal = get_order_prep_summary(self.alice_profile)
        self.assertEqual(len(items), 2)
        self.assertEqual(subtotal, Decimal("8750.00"))  # 4000 + 4750

        # Trying to add 1 more copy exceeds sellable stock (2) and is rejected
        r3 = self.client.post(
            reverse("orders:prep_add"),
            data={"product_id": self.artwork.pk, "option_id": "", "quantity": "1"},
        )
        self.assertRedirects(r3, reverse("catalog:product_detail", args=[self.artwork.slug]))
        self.assertEqual(sum(i.quantity for i in OrderPrepItem.objects.filter(customer=self.alice_profile)), 2)

        # Draft product cannot be added
        r_draft = self.client.post(
            reverse("orders:prep_add"),
            data={"product_id": self.draft_artwork.pk, "option_id": "", "quantity": "1"},
        )
        self.assertEqual(r_draft.status_code, 404)

        # IDOR protection: Bob cannot update or delete Alice's prep item
        alice_item = items[0]
        self.client.force_login(self.bob)
        self.assertEqual(
            self.client.post(reverse("orders:prep_update", args=[alice_item.pk]), data={"quantity": "1"}).status_code,
            404,
        )
        self.assertEqual(
            self.client.post(reverse("orders:prep_remove", args=[alice_item.pk])).status_code,
            404,
        )
        self.assertTrue(OrderPrepItem.objects.filter(pk=alice_item.pk).exists())

        # Alice can remove her own item
        self.client.force_login(self.alice)
        del_resp = self.client.post(reverse("orders:prep_remove", args=[alice_item.pk]))
        self.assertRedirects(del_resp, reverse("orders:prep_list"))
        self.assertEqual(OrderPrepItem.objects.filter(customer=self.alice_profile).count(), 1)
