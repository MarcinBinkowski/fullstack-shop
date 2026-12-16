from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal
from itertools import count
from typing import Any

import pytest
from django.contrib.auth.models import User
from django.core.cache import cache
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.test import APIClient

from apps.catalog.models import Category, Product
from apps.checkout.models import (
    Cart,
    CartItem,
    Coupon,
    Courier,
    Order,
    ShippingMethod,
)
from apps.checkout.services.stripe_gateway import StripeGateway
from apps.geographic.models import Country
from apps.profile.models import Address, Profile
from shopdjango.celery import app
from tests.fakes import FakeStripe, TaskQueue

numbers = count(1)
GATEWAY_METHODS = (
    "create_intent",
    "retrieve_intent",
    "cancel_intent",
    "get_refund_state",
    "refund",
)


@pytest.fixture(autouse=True)
def _empty_cache() -> Iterator[None]:
    """Throttle counters live in the cache."""
    cache.clear()
    yield
    cache.clear()


@pytest.fixture(autouse=True)
def tasks(monkeypatch: pytest.MonkeyPatch) -> TaskQueue:
    queue = TaskQueue()
    monkeypatch.setattr(app, "send_task", queue.send)
    return queue


@pytest.fixture(autouse=True)
def stripe_api(monkeypatch: pytest.MonkeyPatch) -> FakeStripe:
    fake = FakeStripe()
    for name in GATEWAY_METHODS:
        method = getattr(fake, name)
        monkeypatch.setattr(
            StripeGateway,
            name,
            lambda _self, *args, _method=method, **kwargs: _method(*args, **kwargs),
        )
    return fake


@pytest.fixture
def country(db: None) -> Country:
    return Country.objects.get_or_create(code="PL", defaults={"name": "Poland"})[0]


@pytest.fixture
def make_user(db: None) -> Callable[..., User]:
    def make(role: int = Profile.Role.USER, **profile: Any) -> User:
        number = next(numbers)
        user = User.objects.create_user(
            username=f"user{number}",
            email=f"user{number}@example.com",
            password="correct-horse-battery",
        )
        details = {
            "first_name": "Alex",
            "last_name": "Example",
            "phone_number": "+48123456789",
            "date_of_birth": "1990-01-01",
            "role": role,
            **profile,
        }
        for name, value in details.items():
            setattr(user.profile, name, value)
        user.profile.save()
        user.refresh_from_db()
        return user

    return make


@pytest.fixture
def customer(make_user: Callable[..., User]) -> User:
    return make_user()


@pytest.fixture
def stranger(make_user: Callable[..., User]) -> User:
    return make_user()


@pytest.fixture
def employee(make_user: Callable[..., User]) -> User:
    return make_user(Profile.Role.EMPLOYEE)


@pytest.fixture
def admin(make_user: Callable[..., User]) -> User:
    return make_user(Profile.Role.ADMIN)


@pytest.fixture
def client_for() -> Callable[[User | None], APIClient]:
    def make(user: User | None) -> APIClient:
        client = APIClient()
        if user is not None:
            client.force_authenticate(user)
        return client

    return make


@pytest.fixture
def make_product(db: None) -> Callable[..., Product]:
    def make(**values: Any) -> Product:
        number = next(numbers)
        category = Category.objects.get_or_create(
            slug="sport", defaults={"name": "Sport"}
        )[0]
        defaults: dict[str, Any] = {
            "name": f"Product {number}",
            "slug": f"product-{number}",
            "description": "Description",
            "price": Decimal("8.00"),
            "original_price": Decimal("10.00"),
            "sku": f"SKU-{number}",
            "stock_quantity": 10,
            "category": category,
            "is_visible": True,
        }
        return Product.objects.create(**{**defaults, **values})

    return make


@pytest.fixture
def product(make_product: Callable[..., Product]) -> Product:
    return make_product()


@pytest.fixture
def shipping_method(db: None) -> ShippingMethod:
    courier = Courier.objects.create(name="Fast Courier")
    return ShippingMethod.objects.create(
        name="Standard", price=Decimal("5.00"), courier=courier
    )


@pytest.fixture
def make_address(country: Country) -> Callable[..., Address]:
    def make(user: User, **values: Any) -> Address:
        defaults: dict[str, Any] = {
            "address": "1 Main Street",
            "city": "Warsaw",
            "postal_code": "00-001",
            "country": country,
            "is_default": True,
        }
        return Address.objects.create(profile=user.profile, **{**defaults, **values})

    return make


@pytest.fixture
def make_coupon(db: None) -> Callable[..., Coupon]:
    def make(**values: Any) -> Coupon:
        number = next(numbers)
        now = timezone.now()
        defaults: dict[str, Any] = {
            "code": f"CODE{number}",
            "name": "Coupon",
            "discount_amount": Decimal("5.00"),
            "valid_from": now - timedelta(days=1),
            "valid_until": now + timedelta(days=1),
        }
        return Coupon.objects.create(**{**defaults, **values})

    return make


@dataclass
class Shopper:
    """A customer going through checkout over the public API."""

    user: User
    client: APIClient
    address: Address
    method: ShippingMethod

    @property
    def cart(self) -> Cart:
        return Cart.get_or_create_active_cart(self.user)

    def add(self, product: Product, quantity: int = 1) -> None:
        CartItem.objects.create(cart=self.cart, product=product, quantity=quantity)

    def checkout(self, **extra: Any) -> Response:
        return self.client.post(
            "/api/checkout/create_checkout_session/",
            {
                "shipping_address_id": self.address.pk,
                "shipping_method_id": self.method.pk,
                **extra,
            },
            format="json",
        )

    def confirm(self, intent_id: str) -> Response:
        return self.client.post(
            "/api/checkout/confirm_payment_intent/",
            {"session_id": intent_id},
            format="json",
        )


@pytest.fixture
def make_shopper(
    make_user: Callable[..., User],
    make_address: Callable[..., Address],
    client_for: Callable[[User | None], APIClient],
    shipping_method: ShippingMethod,
) -> Callable[[], Shopper]:
    def make() -> Shopper:
        user = make_user()
        return Shopper(user, client_for(user), make_address(user), shipping_method)

    return make


@pytest.fixture
def shopper(make_shopper: Callable[[], Shopper]) -> Shopper:
    return make_shopper()


@pytest.fixture
def buy(stripe_api: FakeStripe) -> Callable[..., Order]:
    """Buy a product from start to finish and return the order."""

    def run(shopper: Shopper, product: Product, quantity: int = 1) -> Order:
        shopper.add(product, quantity)
        started = shopper.checkout()
        assert started.status_code == 200, started.data
        stripe_api.pay(started.data["payment_intent_id"])
        confirmed = shopper.confirm(started.data["payment_intent_id"])
        assert confirmed.status_code == 200, confirmed.data
        return Order.objects.get(order_number=confirmed.data["order_number"])

    return run
