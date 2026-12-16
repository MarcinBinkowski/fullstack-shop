"""Search, sorting, filters, exports and query counts."""

import csv
from collections.abc import Callable
from typing import Any

import pytest
from django.contrib.auth.models import User
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import URLPattern, URLResolver, get_resolver
from rest_framework.test import APIClient

from apps.catalog.models import Category, Product, ProductImage, Tag, WishlistItem
from apps.checkout.models import Order
from tests.conftest import Shopper

pytestmark = pytest.mark.django_db

ClientFor = Callable[[User | None], APIClient]


def list_views() -> dict[str, Any]:
    """Every list endpoint of the API with its viewset."""
    found: dict[str, Any] = {}

    def walk(resolver: URLResolver, prefix: str) -> None:
        for entry in resolver.url_patterns:
            path = prefix + str(entry.pattern).replace("^", "").replace("$", "")
            if isinstance(entry, URLResolver):
                walk(entry, path)
            elif isinstance(entry, URLPattern):
                view = getattr(entry.callback, "cls", None)
                actions = getattr(entry.callback, "actions", {})
                if actions.get("get") == "list" and "format" not in path:
                    found[f"/{path}"] = view

    walk(get_resolver(), "")
    return found


LIST_VIEWS = list_views()


def test_list_views_are_found() -> None:
    assert len(LIST_VIEWS) > 18


@pytest.mark.parametrize("path", LIST_VIEWS)
def test_every_offered_search_and_sort_field_works(
    path: str, admin: User, client_for: ClientFor
) -> None:
    client = client_for(admin)
    assert client.get(path, {"search": "abc"}).status_code == 200
    for field in getattr(LIST_VIEWS[path], "ordering_fields", []):
        response = client.get(path, {"ordering": f"-{field}"})
        assert response.status_code == 200, field


@pytest.mark.parametrize("path", LIST_VIEWS)
def test_malformed_parameters_never_crash(
    path: str, admin: User, client_for: ClientFor
) -> None:
    client = client_for(admin)
    for name in ("id", "ordering", "search", "page_size", "user", "category__in"):
        for value in ("abc", "1,x", "-1", "9" * 30, "'; DROP TABLE x;--"):
            status = client.get(path, {name: value}).status_code
            assert status < 500, (name, value)


def test_page_size_is_capped(
    customer: User, client_for: ClientFor, make_product: Callable[..., Product]
) -> None:
    for _ in range(3):
        make_product()
    data = client_for(customer).get("/api/catalog/products/?page_size=100000").data
    assert data["page_size"] == 100


def count_queries(client: APIClient, path: str) -> int:
    with CaptureQueriesContext(connection) as queries:
        assert client.get(path).status_code == 200
    return len(queries)


@pytest.mark.parametrize(
    "path",
    [
        "/api/catalog/products/",
        "/api/catalog/categories/",
        "/api/catalog/images/",
        "/api/catalog/wishlist/",
        "/api/checkout/carts/",
        "/api/checkout/carts/current/",
        "/api/checkout/items/",
        "/api/checkout/orders/",
        "/api/checkout/shipments/",
        "/api/checkout/payments/",
        "/api/checkout/dashboard/",
        "/api/profile/profiles/",
        "/api/profile/addresses/",
        "/api/checkout/create_checkout_session/",
    ],
)
def test_query_count_does_not_grow_with_rows(
    path: str,
    make_shopper: Callable[[], Shopper],
    make_product: Callable[..., Product],
    buy: Callable[..., Order],
    admin: User,
    client_for: ClientFor,
) -> None:
    viewer = Shopper(admin, client_for(admin), *shared_parts(make_shopper()))

    def grow() -> None:
        for _ in range(3):
            shopper = make_shopper()
            name = f"category-{Category.objects.count()}"
            item = make_product(category=Category.objects.create(name=name, slug=name))
            item.tags.add(Tag.objects.get_or_create(name="T", slug="t")[0])
            ProductImage.objects.create(product=item, image="products/x.png")
            buy(shopper, item)
            viewer.add(item)
            WishlistItem.objects.create(user=admin, product=item)

    def measure() -> int:
        if path.endswith("create_checkout_session/"):
            return count_checkout_reads(viewer)
        return count_queries(viewer.client, path)

    grow()
    measure()
    before = measure()
    grow()
    assert measure() == before


def shared_parts(shopper: Shopper) -> tuple[Any, Any]:
    return shopper.address, shopper.method


def count_checkout_reads(viewer: Shopper) -> int:
    """Checkout writes one stock update per product, but reads must not grow."""
    viewer.address.profile = viewer.user.profile
    viewer.address.save()
    with CaptureQueriesContext(connection) as queries:
        assert viewer.checkout().status_code == 200
    product_reads = [
        query["sql"]
        for query in queries
        if query["sql"].startswith("SELECT") and "FOR UPDATE" not in query["sql"]
    ]
    return len(product_reads)


class TestAnalytics:
    def test_counts_placed_orders_only(
        self,
        make_shopper: Callable[[], Shopper],
        make_product: Callable[..., Product],
        buy: Callable[..., Order],
        admin: User,
        client_for: ClientFor,
    ) -> None:
        item = make_product()
        buy(make_shopper(), item, 2)
        unpaid = make_shopper()
        unpaid.add(item)
        unpaid.checkout()
        cancelled = buy(make_shopper(), item)
        client = client_for(admin)
        client.post(f"/api/checkout/orders/{cancelled.pk}/cancel/")

        data = client.get("/api/checkout/dashboard/?period=24h").data

        assert data["orders_count"] == 1
        assert data["revenue"] == "25.00"
        assert data["items_sold"] == 2
        assert data["products"]["entries"][0]["name"] == item.name
        assert len(data["recent_orders"]) == 1

    def test_invalid_period(self, admin: User, client_for: ClientFor) -> None:
        url = "/api/checkout/dashboard/?period=1y"
        assert client_for(admin).get(url).status_code == 400

    def test_csv_neutralises_formulas(
        self,
        shopper: Shopper,
        product: Product,
        buy: Callable[..., Order],
        employee: User,
        client_for: ClientFor,
    ) -> None:
        order = buy(shopper, product)
        Order.objects.update(buyer_first_name="=HYPERLINK(1)", ship_city="+48")
        response = client_for(employee).get("/api/checkout/orders/export.csv")
        text = response.getvalue().decode()
        rows = list(csv.DictReader(text.splitlines()))
        assert rows[0]["order_number"] == order.order_number
        assert rows[0]["buyer_email"] == shopper.user.email
        assert rows[0]["buyer_first_name"] == "'=HYPERLINK(1)"
        assert rows[0]["shipping_city"] == "'+48"
