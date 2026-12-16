from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from decimal import Decimal
from io import BytesIO
from typing import Any

import pytest
import requests
from django.contrib.auth.models import User
from django.core.files.storage import default_storage
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection
from django.utils import timezone
from PIL import Image
from pytest_django import DjangoCaptureOnCommitCallbacks, Settings
from rest_framework.test import APIClient

from apps.catalog.models import (
    NotificationHistory,
    NotificationPreference,
    Product,
    ProductImage,
    Supplier,
    WishlistItem,
)
from apps.catalog.services.inventory import change_stock
from apps.catalog.services.notification_service import PushRelayClient
from apps.catalog.tasks import announce_started_sales, fan_out_product_alert
from apps.checkout.models import Cart, CartItem, Order
from apps.profile.models import Address
from shopdjango.celery import app
from tests.conftest import Shopper
from tests.fakes import TaskQueue

pytestmark = pytest.mark.django_db

ClientFor = Callable[[User | None], APIClient]


def picture(picture_format: str = "PNG", size: tuple[int, int] = (10, 10)) -> bytes:
    buffer = BytesIO()
    Image.new("RGB", size).save(buffer, picture_format)
    return buffer.getvalue()


@pytest.fixture
def admin_client(admin: User, client_for: ClientFor) -> APIClient:
    return client_for(admin)


class TestProducts:
    def test_edit_does_not_undo_a_sale_made_meanwhile(
        self, admin_client: APIClient, product: Product
    ) -> None:
        change_stock(product.pk, -3)
        response = admin_client.patch(
            f"/api/catalog/products/{product.pk}/", {"name": "New name"}, format="json"
        )
        assert response.status_code == 200
        assert response.data["stock_quantity"] == 7

    @pytest.mark.parametrize(
        "change",
        [
            {"price": "11.00"},
            {"price": "0.00"},
            {"price": "-1.00"},
            {"stock_quantity": -1},
            {"sale_start": "2026-02-01T00:00:00Z", "sale_end": "2026-01-01T00:00:00Z"},
        ],
    )
    def test_impossible_values_are_rejected(
        self, admin_client: APIClient, product: Product, change: dict[str, Any]
    ) -> None:
        url = f"/api/catalog/products/{product.pk}/"
        assert admin_client.patch(url, change, format="json").status_code == 400

    def test_price_filter_and_sort_use_the_price_paid_now(
        self,
        customer: User,
        client_for: ClientFor,
        make_product: Callable[..., Product],
    ) -> None:
        now = timezone.now()
        regular = make_product(price=Decimal("1.00"), original_price=Decimal("50.00"))
        on_sale = make_product(
            price=Decimal("20.00"),
            original_price=Decimal("90.00"),
            sale_start=now - timedelta(days=1),
            sale_end=now + timedelta(days=1),
        )
        client = client_for(customer)
        listed = client.get("/api/catalog/products/?ordering=effective_price").data
        assert [p["id"] for p in listed["results"]] == [on_sale.pk, regular.pk]
        assert listed["results"][0]["current_price"] == "20.00"
        cheap = client.get("/api/catalog/products/?current_price__lte=30").data
        assert [p["id"] for p in cheap["results"]] == [on_sale.pk]

    def test_product_with_orders_is_hidden_instead_of_deleted(
        self,
        admin_client: APIClient,
        shopper: Shopper,
        product: Product,
        buy: Callable[..., Order],
    ) -> None:
        buy(shopper, product)
        response = admin_client.delete(f"/api/catalog/products/{product.pk}/")
        assert response.status_code == 200
        product.refresh_from_db()
        assert product.is_visible is False


class TestImages:
    def upload(self, client: APIClient, product: Product, content: bytes) -> Any:
        file = SimpleUploadedFile("../../evil.html", content, "text/html")
        return client.post(
            "/api/catalog/images/", {"product": product.pk, "image": file}
        )

    def test_stored_under_a_random_safe_name(
        self, admin_client: APIClient, product: Product
    ) -> None:
        response = self.upload(admin_client, product, picture())
        # The uploaded name has a forbidden extension, so it is refused outright.
        assert response.status_code == 400
        file = SimpleUploadedFile("photo.jpeg", picture("PNG"), "image/jpeg")
        response = admin_client.post(
            "/api/catalog/images/", {"product": product.pk, "image": file}
        )
        assert response.status_code == 201, response.data
        name = ProductImage.objects.get().image.name or ""
        assert name.startswith("products/")
        assert name.endswith(".png")
        assert "photo" not in name

    @pytest.mark.parametrize(
        "content",
        [
            b"<svg xmlns='http://www.w3.org/2000/svg'><script>1</script></svg>",
            b"not an image",
            picture("GIF"),
        ],
    )
    def test_other_files_are_rejected(
        self, admin_client: APIClient, product: Product, content: bytes
    ) -> None:
        file = SimpleUploadedFile("photo.png", content, "image/png")
        response = admin_client.post(
            "/api/catalog/images/", {"product": product.pk, "image": file}
        )
        assert response.status_code == 400

    def test_huge_dimensions_are_rejected(
        self, admin_client: APIClient, product: Product, settings: Settings
    ) -> None:
        settings.PRODUCT_IMAGE_MAX_PIXELS = 50
        file = SimpleUploadedFile("photo.png", picture(), "image/png")
        response = admin_client.post(
            "/api/catalog/images/", {"product": product.pk, "image": file}
        )
        assert response.status_code == 400

    def test_one_primary_image_and_files_are_removed(
        self,
        admin_client: APIClient,
        product: Product,
        django_capture_on_commit_callbacks: DjangoCaptureOnCommitCallbacks,
    ) -> None:
        for _ in range(2):
            response = admin_client.post(
                "/api/catalog/images/",
                {
                    "product": product.pk,
                    "image": SimpleUploadedFile("a.png", picture(), "image/png"),
                    "is_primary": True,
                },
            )
            assert response.status_code == 201, response.data
        first, second = ProductImage.objects.order_by("pk")
        assert (first.is_primary, second.is_primary) == (False, True)
        stored = second.image.name or ""
        with django_capture_on_commit_callbacks(execute=True):
            admin_client.delete(f"/api/catalog/images/{second.pk}/")
        first.refresh_from_db()
        assert first.is_primary
        assert not default_storage.exists(stored)


class TestStockMovements:
    def test_deliveries_change_stock(
        self, admin_client: APIClient, product: Product
    ) -> None:
        supplier = Supplier.objects.create(name="Supplier")
        url = "/api/catalog/deliveries/"
        created = admin_client.post(
            url,
            {
                "supplier": supplier.pk,
                "product": product.pk,
                "quantity": 5,
                "delivery_date": timezone.now().isoformat(),
                "cost_per_unit": "1.00",
            },
            format="json",
        )
        assert created.status_code == 201, created.data

        def stock() -> int:
            return Product.objects.get(pk=product.pk).stock_quantity

        assert stock() == 15
        own = f"{url}{created.data['id']}/"
        admin_client.patch(own, {"quantity": 2}, format="json")
        assert stock() == 12
        change_stock(product.pk, -11)
        assert admin_client.delete(own).status_code == 409
        assert stock() == 1

    @pytest.mark.django_db(transaction=True)
    def test_simultaneous_changes_are_all_counted(self, product: Product) -> None:
        def add_one(_: int) -> None:
            change_stock(product.pk, 1)
            connection.close()

        with ThreadPoolExecutor(8) as pool:
            list(pool.map(add_one, range(24)))
        product.refresh_from_db()
        assert product.stock_quantity == 34


class TestCart:
    def test_adding_twice_merges_and_respects_stock(
        self, shopper: Shopper, product: Product
    ) -> None:
        def add(quantity: int) -> Any:
            return shopper.client.post(
                "/api/checkout/items/",
                {"product_id": product.pk, "quantity": quantity},
                format="json",
            )

        assert add(4).status_code == 201
        assert add(4).data["quantity"] == 8
        too_many = add(4)
        assert too_many.status_code == 422
        assert too_many.data["available_stock"] == 10
        assert CartItem.objects.get().quantity == 8
        assert add(0).status_code == 400
        assert add(-1).status_code == 400

    def test_quantity_endpoints(self, shopper: Shopper, product: Product) -> None:
        shopper.add(product, 2)
        base = f"/api/checkout/items/{CartItem.objects.get().pk}/"

        def call(name: str, **data: int) -> Any:
            return shopper.client.post(f"{base}{name}/", data, format="json")

        assert call("increase_quantity", amount=3).data["quantity"] == 5
        assert call("increase_quantity", amount=6).status_code == 422
        assert call("decrease_quantity").data["quantity"] == 4
        assert call("update_quantity", quantity=7).data["total_price"] == "70.00"
        assert call("decrease_quantity", amount=8).status_code == 422
        assert call("decrease_quantity", amount=7).status_code == 204
        assert not CartItem.objects.exists()

    def test_cart_follows_the_current_price(
        self, shopper: Shopper, product: Product
    ) -> None:
        shopper.add(product)
        Product.objects.update(original_price=Decimal("33.00"))
        data = shopper.client.get("/api/checkout/carts/current/").data
        assert data["subtotal"] == data["total"] == "33.00"

    @pytest.mark.django_db(transaction=True)
    def test_simultaneous_first_visits_create_one_cart(self, customer: User) -> None:
        def visit(_: int) -> None:
            Cart.get_or_create_active_cart(customer)
            connection.close()

        with ThreadPoolExecutor(6) as pool:
            list(pool.map(visit, range(6)))
        assert Cart.objects.count() == 1


class TestWishlistAndAddresses:
    def test_wishlist_add_is_repeatable(
        self, customer: User, client_for: ClientFor, product: Product
    ) -> None:
        client = client_for(customer)
        for _ in range(2):
            response = client.post(
                "/api/catalog/wishlist/", {"product_id": product.pk}, format="json"
            )
            assert response.status_code in {200, 201}, response.data
        assert WishlistItem.objects.count() == 1
        check = client.get(f"/api/catalog/wishlist/check/{product.pk}/").data
        assert check["is_in_wishlist"] is True

    def test_new_default_address_replaces_the_old_one(
        self,
        customer: User,
        client_for: ClientFor,
        make_address: Callable[..., Address],
    ) -> None:
        old = make_address(customer)
        response = client_for(customer).post(
            "/api/profile/addresses/",
            {
                "address": "2 Side Street",
                "city": "Gdansk",
                "postal_code": "80-001",
                "country": old.country_id,
                "is_default": True,
            },
            format="json",
        )
        assert response.status_code == 201, response.data
        default = Address.objects.get(is_default=True)
        assert default.city == "Gdansk"


class TestNotifications:
    @pytest.fixture
    def follower(self, customer: User, product: Product) -> User:
        WishlistItem.objects.create(user=customer, product=product)
        NotificationPreference.objects.update_or_create(
            user=customer,
            defaults={"stock_alerts_enabled": True, "price_drop_alerts_enabled": True},
        )
        return customer

    @pytest.fixture
    def relay(
        self, monkeypatch: pytest.MonkeyPatch, settings: Settings
    ) -> list[dict[str, Any]]:
        settings.SIMULATOR_PUSH_RELAY_URL = "http://relay.invalid"
        sent: list[dict[str, Any]] = []
        monkeypatch.setattr(
            PushRelayClient, "send", lambda self, **message: sent.append(message)
        )
        return sent

    def test_restock_is_announced_once_per_person(
        self,
        follower: User,
        product: Product,
        relay: list[dict[str, Any]],
        tasks: TaskQueue,
        django_capture_on_commit_callbacks: DjangoCaptureOnCommitCallbacks,
    ) -> None:
        Product.objects.update(stock_quantity=0)
        with django_capture_on_commit_callbacks(execute=True):
            change_stock(product.pk, 5)
            change_stock(product.pk, 5)
        assert tasks.names() == ["catalog.fan_out_product_alert"]
        _, arguments = tasks.queued[0]
        deliver_all(arguments)
        deliver_all(arguments)
        assert len(relay) == 1
        history = NotificationHistory.objects.get()
        assert (history.user, history.status) == (follower, "sent")

    def test_failure_is_recorded(
        self,
        follower: User,
        product: Product,
        relay: list[dict[str, Any]],
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        def fail(self: PushRelayClient, **message: Any) -> None:
            raise requests.ConnectionError("down")

        monkeypatch.setattr(PushRelayClient, "send", fail)
        deliver_all((product.pk, "stock_available", "event"))
        assert NotificationHistory.objects.get().status == "failed"

    def test_scheduled_sale_is_announced_once(
        self, follower: User, product: Product, relay: list[dict[str, Any]]
    ) -> None:
        now = timezone.now()
        Product.objects.update(
            sale_start=now - timedelta(minutes=1), sale_end=now + timedelta(days=1)
        )
        with eager_tasks():
            announce_started_sales()
            announce_started_sales()
        assert len(relay) == 1
        assert "$8.00" in relay[0]["body"]


class eager_tasks:
    """Run tasks that are started with `.delay()` immediately."""

    def __enter__(self) -> None:
        app.conf.task_always_eager = True

    def __exit__(self, *details: object) -> None:
        app.conf.task_always_eager = False


def deliver_all(arguments: tuple[Any, ...]) -> None:
    with eager_tasks():
        fan_out_product_alert(*arguments)
