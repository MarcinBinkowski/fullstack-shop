from collections.abc import Callable
from typing import Any

import pytest
from django.contrib.auth.models import User
from rest_framework.test import APIClient

from apps.catalog.models import Product
from apps.checkout.models import Order, Shipment
from apps.checkout.serializers import shipment as shipment_serializers
from apps.checkout.services.orders import lock_order
from tests.conftest import Shopper

pytestmark = pytest.mark.django_db

PLACED = "2025-12-31T10:00:00Z"
SHIPPED, DELIVERED = "2026-01-01T10:00:00Z", "2026-01-03T10:00:00Z"


@pytest.fixture
def buy(buy: Callable[..., Order]) -> Callable[..., Order]:
    """Place the order before the dates that these tests ship it on."""

    def run(shopper: Shopper, product: Product) -> Order:
        order = buy(shopper, product)
        Order.objects.filter(pk=order.pk).update(placed_at=PLACED)
        return order

    return run


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ([{"shipped_at": SHIPPED}], "shipped"),
        ([{"shipped_at": SHIPPED}, {"delivered_at": DELIVERED}], "delivered"),
        ([{"shipped_at": SHIPPED, "delivered_at": DELIVERED}], "delivered"),
        ([{"shipped_at": SHIPPED}, {"shipped_at": None}], "confirmed"),
        (
            [
                {"shipped_at": SHIPPED, "delivered_at": DELIVERED},
                {"delivered_at": None},
            ],
            "shipped",
        ),
    ],
)
def test_order_status_follows_shipment(
    changes: list[dict[str, str | None]],
    expected: str,
    shopper: Shopper,
    product: Product,
    buy: Callable[..., Order],
    employee: User,
    client_for: Callable[[User | None], APIClient],
) -> None:
    order = buy(shopper, product)
    url = f"/api/checkout/shipments/{order.shipment.pk}/"
    assert shopper.client.patch(url, changes[0], format="json").status_code == 403
    for change in changes:
        response = client_for(employee).patch(url, change, format="json")
        assert response.status_code == 200, response.data
    assert response.data["order_status"] == expected
    order.refresh_from_db()
    assert order.status == expected


@pytest.mark.parametrize(
    "change",
    [{"delivered_at": DELIVERED}, {"shipped_at": DELIVERED, "delivered_at": SHIPPED}],
)
def test_impossible_dates_are_rejected(
    change: dict[str, str],
    shopper: Shopper,
    product: Product,
    buy: Callable[..., Order],
    employee: User,
    client_for: Callable[[User | None], APIClient],
) -> None:
    order = buy(shopper, product)
    url = f"/api/checkout/shipments/{order.shipment.pk}/"
    response = client_for(employee).patch(url, change, format="json")
    assert response.status_code == 400


def test_cancelled_order_cannot_ship(
    shopper: Shopper,
    product: Product,
    buy: Callable[..., Order],
    admin: User,
    client_for: Callable[[User | None], APIClient],
) -> None:
    order = buy(shopper, product)
    client = client_for(admin)
    client.post(f"/api/checkout/orders/{order.pk}/cancel/")
    response = client.patch(
        f"/api/checkout/shipments/{order.shipment.pk}/",
        {"shipped_at": SHIPPED},
        format="json",
    )
    assert response.status_code == 400
    order.refresh_from_db()
    assert order.status == "cancelled"


def test_stale_edit_does_not_undo_shipping(
    shopper: Shopper,
    product: Product,
    buy: Callable[..., Order],
    employee: User,
    client_for: Callable[[User | None], APIClient],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A colleague marks the order as shipped after this request has loaded it."""
    order = buy(shopper, product)

    def ship_meanwhile(order_id: int) -> Any:
        Shipment.objects.filter(order_id=order_id).update(shipped_at=SHIPPED)
        return lock_order(order_id)

    monkeypatch.setattr(shipment_serializers, "lock_order", ship_meanwhile)
    response = client_for(employee).patch(
        f"/api/checkout/shipments/{order.shipment.pk}/",
        {"shipping_address": "2 New Street"},
        format="json",
    )
    assert response.status_code == 200
    assert response.data["order_status"] == "shipped"
    assert response.data["shipping_address"] == "2 New Street"
