"""Upgrades a database that has the old structure and imperfect data."""

from collections.abc import Iterator
from datetime import timedelta
from decimal import Decimal
from typing import Any

import pytest
from django.core.management import call_command
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.utils import timezone

pytestmark = pytest.mark.django_db(transaction=True)

OLD = [
    ("catalog", "0009_remove_productimage_alt_text_and_more"),
    ("checkout", "0012_alter_shipment_options_remove_shipment_courier_and_more"),
    ("profile", "0007_delete_roleassignment"),
]


def migrate(targets: list[tuple[str, str]]) -> Any:
    executor = MigrationExecutor(connection)
    executor.migrate(targets)
    return MigrationExecutor(connection).loader.project_state(targets).apps


@pytest.fixture
def old_apps() -> Iterator[Any]:
    yield migrate(OLD)
    call_command("flush", interactive=False, verbosity=0)
    call_command("migrate", verbosity=0)


def latest() -> list[tuple[str, str]]:
    graph = MigrationExecutor(connection).loader.graph
    return [
        node
        for node in graph.leaf_nodes()
        if node[0] in {"catalog", "checkout", "profile"}
    ]


def test_old_data_survives_the_upgrade(old_apps: Any) -> None:
    def old(app: str, name: str) -> Any:
        return old_apps.get_model(app, name).objects

    now = timezone.now()
    user = old("auth", "User").create(username="old", email="old@example.com")
    profile = old("profile", "Profile").create(
        user=user, first_name="Old", last_name="Buyer", phone_number="123"
    )
    country = old("geographic", "Country").create(code="PL", name="Poland")
    address, _ = [
        old("profile", "Address").create(
            profile=profile,
            address=street,
            city="Warsaw",
            postal_code="00-001",
            country=country,
            is_default=True,
        )
        for street in ("First", "Second")
    ]
    category = old("catalog", "Category").create(name="Sport", slug="sport")
    product, second = [
        old("catalog", "Product").create(
            name=name,
            slug=name,
            sku=name,
            description="",
            price=Decimal("20.00"),
            original_price=Decimal("10.00"),
            category=category,
            sale_start=now,
            sale_end=now - timedelta(days=1),
        )
        for name in ("one", "two")
    ]
    carts = [old("checkout", "Cart").create(user=user, status="active") for _ in "ab"]
    for cart, item in zip(carts, (product, second), strict=True):
        old("checkout", "CartItem").create(
            cart=cart, product=item, quantity=1, unit_price=Decimal("1.00")
        )
    courier = old("checkout", "Courier").create(name="Courier")
    method = old("checkout", "ShippingMethod").create(
        name="Standard", price=Decimal("-1.00"), courier=courier
    )
    coupon = old("checkout", "Coupon").create(
        code="OLD",
        name="Old",
        discount_amount=Decimal("0.00"),
        valid_from=now,
        valid_until=now - timedelta(days=1),
    )
    payment = old("checkout", "Payment").create(user=user, amount=Decimal("10.00"))
    order = old("checkout", "Order").create(
        user=user,
        order_number="ORD-OLD",
        status="confirmed",
        subtotal=Decimal("10.00"),
        total=Decimal("10.00"),
        payment=payment,
        shipping_address=address,
        shipping_method=method,
        applied_coupon=coupon,
    )
    old("checkout", "OrderItem").create(
        order=order,
        product=product,
        quantity=1,
        unit_price=Decimal("10.00"),
        total_price=Decimal("10.00"),
    )
    old("checkout", "Invoice").create(
        order=order, invoice_number="INV-OLD", html_content="1"
    )
    paid, _ = [
        old("checkout", "Payment").create(
            user=user,
            amount=Decimal("10.00"),
            status="completed",
            stripe_payment_intent_id="pi_twice",
        )
        for _ in "ab"
    ]
    for number, status, owned_payment in (
        ("ORD-UNPAID", "pending", None),
        ("ORD-PAID", "pending", paid),
    ):
        old("checkout", "Order").create(
            user=user,
            order_number=number,
            status=status,
            subtotal=Decimal("10.00"),
            total=Decimal("10.00"),
            payment=owned_payment,
            shipping_address=address,
            shipping_method=method,
        )

    apps = migrate(latest())

    def new(app: str, name: str) -> Any:
        return apps.get_model(app, name).objects

    states = {
        row.order_number: (row.status, row.placed_at is not None)
        for row in new("checkout", "Order").exclude(order_number="ORD-OLD")
    }
    assert states == {
        "ORD-UNPAID": ("cancelled", False),
        "ORD-PAID": ("confirmed", True),
    }
    unpaid = new("checkout", "Shipment").filter(order__order_number="ORD-UNPAID")
    assert not unpaid.exists()
    linked = new("checkout", "Payment").get(stripe_payment_intent_id="pi_twice")
    assert linked.order.order_number == "ORD-PAID"
    assert new("checkout", "Payment").filter(metadata__duplicate_of="pi_twice").exists()

    upgraded = new("checkout", "Order").get(order_number="ORD-OLD")
    assert upgraded.placed_at == upgraded.created_at
    assert upgraded.buyer_email == "old@example.com"
    assert upgraded.buyer_first_name == "Old"
    assert (upgraded.ship_address, upgraded.ship_country) == ("First", "Poland")
    assert (upgraded.shipping_method_name, upgraded.courier_name) == (
        "Standard",
        "Courier",
    )
    assert upgraded.coupon_code == "OLD"
    assert new("checkout", "OrderItem").get().product_name == "one"
    assert new("checkout", "Shipment").filter(order_id=upgraded.pk).count() == 1
    assert not new("checkout", "Invoice").exists()
    assert new("checkout", "InvoiceTemplate").filter(is_default=True).count() == 1

    active = new("checkout", "Cart").get(status="active")
    assert active.items.count() == 2
    assert new("profile", "Address").filter(is_default=True).count() == 1
    for repaired in new("catalog", "Product").all():
        assert repaired.price == repaired.original_price == Decimal("10.00")
        assert repaired.sale_start is None


def test_models_match_migrations() -> None:
    call_command("makemigrations", check=True, dry_run=True, verbosity=0)
