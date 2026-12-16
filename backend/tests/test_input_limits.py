"""Unusual but possible input gets a clear answer, never a crash or a long wait."""

import io
from collections.abc import Callable
from datetime import timedelta
from decimal import Decimal
from typing import Any

import pytest
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from PIL import Image
from rest_framework.test import APIClient

from apps.catalog.models import (
    Manufacturer,
    Product,
    ProductDelivery,
    Supplier,
    WishlistItem,
)
from apps.catalog.models.notification import (
    NotificationHistory,
    NotificationPreference,
    NotificationType,
)
from apps.catalog.serializers.product_image import ProductImageSerializer
from apps.catalog.services.alerts import sale_event_key
from apps.catalog.services.deliveries import delete_delivery, update_delivery
from apps.catalog.services.inventory import MAX_STOCK, change_stock, receive_stock
from apps.catalog.tasks import announce_started_sales, fan_out_product_alert
from apps.checkout.models import Cart, CartItem, Order, Payment
from apps.checkout.services.carts import add_item, change_quantity
from apps.geographic.models import Country
from shopdjango.exceptions import BusinessError
from tests.conftest import Shopper
from tests.fakes import TaskQueue

pytestmark = pytest.mark.django_db

ClientFor = Callable[[User | None], APIClient]
MakeProduct = Callable[..., Product]


@pytest.mark.parametrize(
    "number", ["-1e999999", "1e999999", "1e-999999", "0e999999", "-1e50", "NaN", "x"]
)
@pytest.mark.parametrize(
    "name",
    ["id", "stock_quantity__gte", "price__gte", "current_price__lte", "category__in"],
)
def test_extreme_numbers_in_product_filters_are_refused(
    name: str, number: str, customer: User, client_for: ClientFor
) -> None:
    response = client_for(customer).get("/api/catalog/products/", {name: number})
    assert response.status_code == 400


@pytest.mark.parametrize(
    "path",
    ["/api/catalog/categories/", "/api/checkout/orders/", "/api/profile/addresses/"],
)
def test_extreme_numbers_in_other_filters_are_refused(
    path: str, customer: User, client_for: ClientFor
) -> None:
    response = client_for(customer).get(path, {"id": "-1e999999"})
    assert response.status_code == 400


def test_ordinary_number_filters_work(
    customer: User, client_for: ClientFor, make_product: MakeProduct
) -> None:
    cheap = make_product(original_price=Decimal("9.50"))
    make_product(original_price=Decimal("20.00"))
    response = client_for(customer).get(
        "/api/catalog/products/", {"current_price__gte": "0.01", "price__lte": "9.50"}
    )
    assert cheap.pk in [row["id"] for row in response.json()["results"]]


def test_equal_rows_keep_their_place_between_pages(
    customer: User, client_for: ClientFor, make_product: MakeProduct
) -> None:
    expected = {make_product().pk for _ in range(45)}
    seen: list[int] = []
    for page in ("1", "2", "3", "4", "5"):
        response = client_for(customer).get(
            "/api/catalog/products/", {"ordering": "-effective_price", "page": page}
        )
        seen += [row["id"] for row in response.json()["results"]]
    assert len(seen) == 45
    assert set(seen) == expected


def test_manufacturers_with_similar_names_get_their_own_slug(
    admin: User, client_for: ClientFor
) -> None:
    for name in ["Nike", "nike", "Nike!", "Адидас", "Найк"]:
        response = client_for(admin).post(
            "/api/catalog/manufacturers/", {"name": name}, format="json"
        )
        assert response.status_code == 201, name
    slugs = set(Manufacturer.objects.values_list("slug", flat=True))
    assert slugs == {"nike", "nike-2", "nike-3", "manufacturer", "manufacturer-2"}


def test_a_website_that_grows_too_long_is_refused(
    admin: User, client_for: ClientFor
) -> None:
    response = client_for(admin).post(
        "/api/catalog/manufacturers/",
        {"name": "Long", "website": f"example.com/{'a' * 186}"},
        format="json",
    )
    assert response.status_code == 400
    assert "website" in response.json()


@pytest.mark.parametrize("body", [[], ["PL"], "PL", {"code": 5}, {"code": "1!"}])
def test_malformed_countries_are_refused(
    body: Any, admin: User, client_for: ClientFor
) -> None:
    if isinstance(body, dict):
        body = {"name": "Somewhere", **body}
    response = client_for(admin).post("/api/geographic/countries/", body, format="json")
    assert response.status_code == 400


def test_a_removed_cart_item_can_be_decreased_again(
    customer: User, product: Product
) -> None:
    item = add_item(customer, product, 1)
    assert change_quantity(item.pk, delta=-1) is None
    assert change_quantity(item.pk, delta=-1) is None
    assert change_quantity(item.pk, quantity=0) is None


def test_the_cart_limit_counts_what_is_already_there(
    customer: User, client_for: ClientFor, make_product: MakeProduct
) -> None:
    product = make_product(stock_quantity=5000)
    client = client_for(customer)
    body = {"product_id": product.pk, "quantity": 1000}
    assert client.post("/api/checkout/items/", body).status_code == 201
    refused = client.post("/api/checkout/items/", {**body, "quantity": 1})
    assert refused.status_code == 422
    assert CartItem.objects.get().quantity == 1000


@pytest.fixture
def delivery_body(product: Product) -> dict[str, Any]:
    supplier = Supplier.objects.create(name="Supplier")
    return {
        "supplier": supplier.pk,
        "product": product.pk,
        "quantity": 5,
        "delivery_date": timezone.now().isoformat(),
        "cost_per_unit": "1.00",
    }


def test_stock_cannot_overflow(
    admin: User, client_for: ClientFor, delivery_body: dict[str, Any], product: Product
) -> None:
    response = client_for(admin).post(
        "/api/catalog/deliveries/", {**delivery_body, "quantity": 2147483647}
    )
    assert response.status_code == 422
    product.refresh_from_db()
    assert product.stock_quantity == 10
    assert not ProductDelivery.objects.exists()


def test_a_future_delivery_is_refused(
    admin: User, client_for: ClientFor, delivery_body: dict[str, Any], product: Product
) -> None:
    later = (timezone.now() + timedelta(days=1)).isoformat()
    client = client_for(admin)
    refused = client.post(
        "/api/catalog/deliveries/", {**delivery_body, "delivery_date": later}
    )
    assert refused.status_code == 400
    assert client.post("/api/catalog/deliveries/", delivery_body).status_code == 201
    product.refresh_from_db()
    assert product.stock_quantity == 15


def test_a_deleted_delivery_is_not_found() -> None:
    for change in (delete_delivery, update_delivery):
        with pytest.raises(Exception, match="No .* matches|Not found"):
            change(999_999)


def test_a_birth_date_in_the_future_is_refused(
    customer: User, client_for: ClientFor
) -> None:
    client = client_for(customer)
    url = "/api/profile/profiles/me/"
    tomorrow = (timezone.localdate() + timedelta(days=1)).isoformat()
    assert client.patch(url, {"date_of_birth": tomorrow}).status_code == 400
    assert client.patch(url, {"date_of_birth": "2000-02-29"}).status_code == 200


@pytest.mark.parametrize(
    ("phone", "status"),
    [("-", 400), ("()", 400), ("12345", 400), ("+48 123-456-789", 200), ("", 200)],
)
def test_a_phone_number_needs_digits(
    phone: str, status: int, customer: User, client_for: ClientFor
) -> None:
    response = client_for(customer).patch(
        "/api/profile/profiles/me/", {"phone_number": phone}
    )
    assert response.status_code == status


@pytest.mark.parametrize("field", ["max_uses", "max_uses_per_user"])
def test_a_coupon_must_be_usable(
    field: str, admin: User, client_for: ClientFor
) -> None:
    now = timezone.now()
    response = client_for(admin).post(
        "/api/checkout/coupons/",
        {
            "code": "NEVER",
            "name": "Never",
            "discount_amount": "5.00",
            "valid_from": now.isoformat(),
            "valid_until": (now + timedelta(days=1)).isoformat(),
            field: 0,
        },
    )
    assert response.status_code == 400
    assert field in response.json()


def _follow(user: User, product: Product) -> None:
    NotificationPreference.objects.update_or_create(
        user=user, defaults={"price_drop_alerts_enabled": True}
    )
    WishlistItem.objects.create(user=user, product=product)


def test_a_sale_without_a_lower_price_is_not_announced(
    customer: User, make_product: MakeProduct, tasks: TaskQueue
) -> None:
    now = timezone.now()
    product = make_product(
        price=Decimal("10.00"),
        original_price=Decimal("10.00"),
        sale_start=now - timedelta(hours=1),
        sale_end=now + timedelta(hours=1),
    )
    _follow(customer, product)
    announce_started_sales()
    assert tasks.names() == []
    key = sale_event_key(product)
    fan_out_product_alert(product.pk, NotificationType.PRICE_DROP, key)
    assert not NotificationHistory.objects.exists()


def test_a_replaced_sale_is_not_announced_again(
    customer: User, make_product: MakeProduct, tasks: TaskQueue
) -> None:
    now = timezone.now()
    product = make_product(
        price=Decimal("8.00"),
        original_price=Decimal("10.00"),
        sale_start=now - timedelta(hours=1),
        sale_end=now + timedelta(hours=1),
    )
    _follow(customer, product)
    first = sale_event_key(product)
    product.price = Decimal("7.00")
    product.save()
    for key in (first, sale_event_key(product)):
        fan_out_product_alert(product.pk, NotificationType.PRICE_DROP, key)
    assert "$7.00" in NotificationHistory.objects.get().body


def test_a_phone_photo_with_a_second_picture_is_a_jpeg(product: Product) -> None:
    buffer = io.BytesIO()
    first, second = (Image.new("RGB", (8, 8), color) for color in ("red", "blue"))
    first.save(buffer, "MPO", save_all=True, append_images=[second])
    upload = SimpleUploadedFile("photo.jpg", buffer.getvalue(), "image/jpeg")
    serializer = ProductImageSerializer(data={"product": product.pk, "image": upload})
    assert serializer.is_valid(), serializer.errors
    assert serializer.validated_data["image"].name == "image.jpg"


def test_an_old_payment_without_an_order_is_explained(shopper: Shopper) -> None:
    Payment.objects.create(
        user=shopper.user,
        amount=Decimal("5.00"),
        status=Payment.PaymentStatus.COMPLETED,
        stripe_payment_intent_id="pi_old",
    )
    response = shopper.confirm("pi_old")
    assert response.status_code == 409
    assert response.data["code"] == "order_missing"


@pytest.mark.parametrize(("price", "quantity"), [("99999999.99", 2), ("500000.00", 2)])
def test_an_order_too_large_to_charge_is_refused(
    price: str, quantity: int, shopper: Shopper, make_product: MakeProduct
) -> None:
    amount = Decimal(price)
    shopper.add(make_product(price=amount, original_price=amount), quantity)
    total = amount * quantity + shopper.method.price
    response = shopper.checkout(expected_total=str(total))
    assert response.status_code == 422
    assert response.data["code"] == "total_too_high"
    assert not Order.objects.exists()


def test_a_cart_of_any_value_can_be_read(
    shopper: Shopper, make_product: MakeProduct
) -> None:
    price = Decimal("99999999.99")
    for _ in range(11):
        shopper.add(make_product(price=price, original_price=price), 1000)
    response = shopper.client.get("/api/checkout/carts/current/")
    assert response.status_code == 200
    assert "1099999999890.00" in str(response.json())


def test_an_old_cart_over_the_limit_cannot_be_bought(
    shopper: Shopper, make_product: MakeProduct
) -> None:
    product = make_product(
        price=Decimal("1.00"), original_price=Decimal("1.00"), stock_quantity=5000
    )
    shopper.add(product, 1001)
    response = shopper.checkout()
    assert response.status_code == 422
    assert response.data["code"] == "invalid_quantity"
    item = CartItem.objects.get()
    assert change_quantity(item.pk, delta=-1) is not None
    assert shopper.checkout().status_code == 200


def test_nothing_is_added_to_a_cart_that_was_just_ordered(
    customer: User, product: Product, monkeypatch: pytest.MonkeyPatch
) -> None:
    ordered = Cart.objects.create(user=customer, status=Cart.CartStatus.CONVERTED)
    monkeypatch.setattr(Cart, "get_or_create_active_cart", lambda user: ordered)
    with pytest.raises(BusinessError) as refused:
        add_item(customer, product, 1)
    assert refused.value.error_code == "cart_changed"
    assert not CartItem.objects.exists()


def test_returned_units_fit_even_when_stock_is_full(make_product: MakeProduct) -> None:
    product = make_product(stock_quantity=MAX_STOCK)
    assert change_stock(product.pk, 1).stock_quantity == MAX_STOCK + 1
    with pytest.raises(BusinessError):
        receive_stock(product.pk, 1)


def test_an_old_country_code_must_be_corrected(
    admin: User, client_for: ClientFor
) -> None:
    country = Country.objects.bulk_create([Country(code="1!", name="Old")])[0]
    url = f"/api/geographic/countries/{country.pk}/"
    client = client_for(admin)
    refused = client.patch(url, {"name": "New"}, format="json")
    assert refused.status_code == 400
    assert "code" in refused.json()
    accepted = client.patch(url, {"name": "New", "code": "nw"}, format="json")
    assert accepted.status_code == 200


@pytest.mark.parametrize("shift", [timedelta(days=1), timedelta(days=-1)])
def test_a_shipping_date_must_fit_the_order(
    shift: timedelta,
    shopper: Shopper,
    product: Product,
    buy: Callable[..., Order],
    employee: User,
    client_for: ClientFor,
) -> None:
    url = f"/api/checkout/shipments/{buy(shopper, product).shipment.pk}/"
    client = client_for(employee)
    moment = timezone.now() + shift
    refused = client.patch(url, {"shipped_at": moment.isoformat()}, format="json")
    assert refused.status_code == 400
    this_minute = timezone.now().replace(second=0, microsecond=0)
    accepted = client.patch(url, {"shipped_at": this_minute.isoformat()}, format="json")
    assert accepted.status_code == 200
