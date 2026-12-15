from datetime import timedelta
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import CustomerAddress, CustomerProfile, User
from apps.accounts.services import save_customer_address
from apps.catalog.models import Category, Product, ProductOption
from apps.inventory.models import InventoryItem
from apps.inventory.services import adjust_stock
from apps.orders.models import Order, OrderPrepItem, OrderQuote
from apps.orders.services import add_to_order_prep, issue_order_quote


class M8OrdersAndQuotesTests(TestCase):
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
        self.alice_address = save_customer_address(
            profile=self.alice_profile,
            address=CustomerAddress(
                recipient_name="Alice Deshmukh",
                address_line_1="14 Prabhat Road",
                city="Pune",
                state="Maharashtra",
                postal_code="411004",
            ),
        )

        self.bob = User.objects.create_user(
            email="bob@example.com",
            password="GalleryPass!2026",
            email_verified=True,
        )
        self.bob_profile = CustomerProfile.objects.create(user=self.bob, display_name="Bob")

        self.category = Category.objects.create(name="Paintings")
        self.artwork = Product.objects.create(
            category=self.category,
            name="Deccan Mist",
            description="Acrylic on canvas.",
            base_price=Decimal("4500.00"),
            publication_status=Product.PublicationStatus.PUBLISHED,
        )
        self.frame_opt = ProductOption.objects.create(
            product=self.artwork,
            label="Frame",
            value="Teak Wood Frame",
            price_adjustment=Decimal("800.00"),
        )
        adjust_stock(product=self.artwork, new_available_quantity=2, reason="Opening stock")

    def _submit_alice_order(self, quantity: int = 1) -> Order:
        add_to_order_prep(
            profile=self.alice_profile,
            product=self.artwork,
            option=self.frame_opt,
            quantity=quantity,
        )
        self.client.force_login(self.alice)
        resp = self.client.post(
            reverse("orders:order_submit"),
            data={
                "address": str(self.alice_address.pk),
                "customer_note": "Please pack securely.",
            },
        )
        order = Order.objects.get(customer=self.alice_profile)
        self.assertRedirects(
            resp, reverse("orders:order_detail", args=[order.order_reference])
        )
        return order

    def test_order_submission_snapshots_survive_catalogue_and_address_edits(self) -> None:
        order = self._submit_alice_order(quantity=1)
        self.assertEqual(order.status, Order.Status.SUBMITTED_PENDING_REVIEW)
        self.assertEqual(order.items_subtotal_snapshot, Decimal("5300.00"))
        self.assertFalse(order.stock_reserved)
        self.assertEqual(OrderPrepItem.objects.filter(customer=self.alice_profile).count(), 0)

        # Stock is NOT reserved yet until creator issues quote (D-030)
        inv = InventoryItem.objects.get(product=self.artwork)
        self.assertEqual(inv.reserved_quantity, 0)

        # Mutate product name/price and customer address afterward
        self.artwork.name = "Renamed Artwork"
        self.artwork.base_price = Decimal("9999.00")
        self.artwork.save()
        self.alice_address.city = "Nagpur"
        self.alice_address.save()

        order.refresh_from_db()
        item = order.items.first()
        self.assertEqual(item.product_name_snapshot, "Deccan Mist")
        self.assertEqual(item.unit_price_snapshot, Decimal("5300.00"))
        self.assertEqual(order.shipping_city, "Pune")

    def test_creator_quote_versioning_expiry_rejection_and_approval_with_stock_lifecycle(self) -> None:
        order = self._submit_alice_order(quantity=1)

        # Non-staff cannot access creator issue-quote admin endpoint
        self.client.force_login(self.alice)
        self.assertEqual(
            self.client.get(reverse("admin:orders_order_issue_quote", args=[order.pk])).status_code,
            302,
        )

        # Creator issues quote v1 (valid 48h) via Unfold admin view -> reserves 1 copy
        self.client.force_login(self.creator)
        issue_url = reverse("admin:orders_order_issue_quote", args=[order.pk])
        q1_resp = self.client.post(
            issue_url,
            data={
                "shipping_amount": "350.00",
                "extra_charges_amount": "150.00",
                "validity_hours": "48",
                "notes": "Includes protective crate.",
            },
        )
        self.assertEqual(q1_resp.status_code, 302)
        order.refresh_from_db()
        inv = InventoryItem.objects.get(product=self.artwork)
        self.assertEqual(order.status, Order.Status.AWAITING_CUSTOMER_QUOTE_DECISION)
        self.assertTrue(order.stock_reserved)
        self.assertEqual(inv.reserved_quantity, 1)
        self.assertEqual(order.grand_total, Decimal("5800.00"))

        q1 = OrderQuote.objects.get(order=order, version=1)
        self.assertEqual(q1.total, Decimal("5800.00"))
        self.assertTrue(q1.is_active)

        # Creator revises quote -> v2 created, v1 preserved as superseded, stock NOT double-reserved
        q2 = issue_order_quote(
            order=order,
            shipping_amount=Decimal("250.00"),
            extra_charges_amount=Decimal("0.00"),
            notes="Updated shipping rate.",
            validity_hours=72,
            actor=self.creator,
        )
        q1.refresh_from_db()
        inv.refresh_from_db()
        self.assertEqual(q1.decision, OrderQuote.Decision.SUPERSEDED)
        self.assertFalse(q1.is_active)
        self.assertEqual(q1.total, Decimal("5800.00"))
        self.assertEqual(q2.version, 2)
        self.assertEqual(q2.total, Decimal("5550.00"))
        self.assertEqual(inv.reserved_quantity, 1)

        # Expire v2 -> attempting to approve fails and releases reserved stock (D-030, D-033)
        OrderQuote.objects.filter(pk=q2.pk).update(expires_at=timezone.now() - timedelta(hours=1))
        self.client.force_login(self.alice)
        exp_resp = self.client.post(
            reverse("orders:quote_approve", args=[order.order_reference, q2.pk])
        )
        self.assertRedirects(
            exp_resp, reverse("orders:order_detail", args=[order.order_reference])
        )
        q2.refresh_from_db()
        order.refresh_from_db()
        inv.refresh_from_db()
        self.assertEqual(q2.decision, OrderQuote.Decision.EXPIRED)
        self.assertFalse(order.stock_reserved)
        self.assertEqual(inv.reserved_quantity, 0)

        # Creator issues v3 -> reserves 1 copy again; Alice rejects -> releases stock
        q3 = issue_order_quote(
            order=order,
            shipping_amount=Decimal("250.00"),
            validity_hours=72,
            actor=self.creator,
        )
        inv.refresh_from_db()
        self.assertEqual(inv.reserved_quantity, 1)

        rej_resp = self.client.post(
            reverse("orders:quote_reject", args=[order.order_reference, q3.pk])
        )
        self.assertRedirects(
            rej_resp, reverse("orders:order_detail", args=[order.order_reference])
        )
        order.refresh_from_db()
        inv.refresh_from_db()
        self.assertEqual(order.status, Order.Status.QUOTE_REJECTED)
        self.assertFalse(order.stock_reserved)
        self.assertEqual(inv.reserved_quantity, 0)

        # Creator issues v4 -> Alice approves -> order moves to awaiting_payment (stock stays reserved)
        q4 = issue_order_quote(
            order=order,
            shipping_amount=Decimal("200.00"),
            validity_hours=72,
            actor=self.creator,
        )

        # IDOR protection: Bob cannot view, approve, or reject Alice's order/quote
        self.client.force_login(self.bob)
        self.assertEqual(
            self.client.get(reverse("orders:order_detail", args=[order.order_reference])).status_code,
            404,
        )
        self.assertEqual(
            self.client.post(
                reverse("orders:quote_approve", args=[order.order_reference, q4.pk])
            ).status_code,
            404,
        )
        self.assertEqual(
            self.client.post(
                reverse("orders:quote_reject", args=[order.order_reference, q4.pk])
            ).status_code,
            404,
        )

        # Alice approves v4
        self.client.force_login(self.alice)
        ok_resp = self.client.post(
            reverse("orders:quote_approve", args=[order.order_reference, q4.pk])
        )
        self.assertRedirects(
            ok_resp, reverse("orders:order_detail", args=[order.order_reference])
        )
        order.refresh_from_db()
        q4.refresh_from_db()
        inv.refresh_from_db()
        self.assertEqual(order.status, Order.Status.AWAITING_PAYMENT)
        self.assertEqual(q4.decision, OrderQuote.Decision.APPROVED)
        self.assertTrue(order.stock_reserved)
        self.assertEqual(inv.reserved_quantity, 1)

    def test_cannot_issue_quote_when_insufficient_sellable_stock(self) -> None:
        order = self._submit_alice_order(quantity=2)
        adjust_stock(product=self.artwork, new_available_quantity=1, reason="Damaged 1 copy")
        with self.assertRaises(ValidationError):
            issue_order_quote(
                order=order,
                shipping_amount=Decimal("300.00"),
                actor=self.creator,
            )
