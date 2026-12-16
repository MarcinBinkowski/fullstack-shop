"""Who may do what: accounts, roles, sessions and ownership."""

from collections.abc import Callable
from typing import Any

import pytest
from django.contrib.auth.models import User
from django.urls import URLPattern, URLResolver, get_resolver
from rest_framework.test import APIClient

from apps.catalog.models import NotificationPreference, Product
from apps.checkout.models import CartItem, Coupon, InvoiceTemplate, Order
from apps.profile.models import Address, Profile
from tests.conftest import Shopper

pytestmark = pytest.mark.django_db

ClientFor = Callable[[User | None], APIClient]

# Endpoint, then the status for a customer, an employee and an admin.
READ_ACCESS = [
    ("/api/catalog/products/", 200, 200, 200),
    ("/api/catalog/categories/", 200, 200, 200),
    ("/api/catalog/manufacturers/", 200, 200, 200),
    ("/api/catalog/tags/", 200, 200, 200),
    ("/api/catalog/images/", 200, 200, 200),
    ("/api/catalog/wishlist/", 200, 200, 200),
    ("/api/catalog/suppliers/", 403, 200, 200),
    ("/api/catalog/deliveries/", 403, 200, 200),
    ("/api/catalog/notifications/preferences/", 403, 200, 200),
    ("/api/catalog/notifications/preferences/me/", 200, 200, 200),
    ("/api/catalog/notifications/history/", 200, 200, 200),
    ("/api/geographic/countries/", 200, 200, 200),
    ("/api/profile/profiles/", 200, 200, 200),
    ("/api/profile/addresses/", 200, 200, 200),
    ("/api/checkout/carts/current/", 200, 200, 200),
    ("/api/checkout/items/", 200, 200, 200),
    ("/api/checkout/orders/", 200, 200, 200),
    ("/api/checkout/payments/", 200, 200, 200),
    ("/api/checkout/shipments/", 200, 200, 200),
    ("/api/checkout/invoices/", 200, 200, 200),
    ("/api/checkout/shipping-methods/", 200, 200, 200),
    ("/api/checkout/couriers/", 200, 200, 200),
    ("/api/checkout/coupon-redemptions/", 200, 200, 200),
    ("/api/checkout/coupons/", 403, 200, 200),
    ("/api/checkout/order-notes/", 403, 200, 200),
    ("/api/checkout/invoice-templates/", 403, 200, 200),
    ("/api/checkout/invoice-templates/variables/", 403, 200, 200),
    ("/api/checkout/dashboard/", 403, 200, 200),
    ("/api/checkout/orders/export.csv", 403, 200, 200),
]

# An empty body is invalid, so 400 means that the caller was let through.
CREATE_ACCESS = [
    ("/api/catalog/products/", 403, 403, 400),
    ("/api/catalog/categories/", 403, 403, 400),
    ("/api/catalog/manufacturers/", 403, 403, 400),
    ("/api/catalog/tags/", 403, 403, 400),
    ("/api/catalog/images/", 403, 403, 400),
    ("/api/catalog/suppliers/", 403, 403, 400),
    ("/api/geographic/countries/", 403, 403, 400),
    ("/api/checkout/shipping-methods/", 403, 403, 400),
    ("/api/checkout/couriers/", 403, 403, 400),
    ("/api/checkout/coupons/", 403, 403, 400),
    ("/api/checkout/invoice-templates/", 403, 403, 400),
    ("/api/checkout/order-notes/", 403, 400, 400),
    ("/api/checkout/orders/", 405, 405, 405),
    ("/api/checkout/payments/", 405, 405, 405),
    ("/api/checkout/shipments/", 403, 405, 405),
    ("/api/checkout/invoices/", 405, 405, 405),
    ("/api/checkout/carts/", 405, 405, 405),
    ("/api/checkout/coupon-redemptions/", 405, 405, 405),
    ("/api/profile/profiles/", 405, 405, 405),
]


def api_paths(resolver: URLResolver, prefix: str = "") -> list[str]:
    paths: list[str] = []
    for entry in resolver.url_patterns:
        path = prefix + str(entry.pattern)
        if isinstance(entry, URLResolver):
            paths += api_paths(entry, path)
        elif isinstance(entry, URLPattern) and path.startswith("api/"):
            paths.append(path)
    return paths


@pytest.mark.parametrize(("path", "customer_", "employee_", "admin_"), READ_ACCESS)
def test_read_access(
    path: str,
    customer_: int,
    employee_: int,
    admin_: int,
    customer: User,
    employee: User,
    admin: User,
    client_for: ClientFor,
) -> None:
    assert client_for(None).get(path).status_code == 401
    for user, expected in (
        (customer, customer_),
        (employee, employee_),
        (admin, admin_),
    ):
        assert client_for(user).get(path).status_code == expected


@pytest.mark.parametrize(("path", "customer_", "employee_", "admin_"), CREATE_ACCESS)
def test_create_access(
    path: str,
    customer_: int,
    employee_: int,
    admin_: int,
    customer: User,
    employee: User,
    admin: User,
    client_for: ClientFor,
) -> None:
    assert client_for(None).post(path, {}, format="json").status_code == 401
    for user, expected in (
        (customer, customer_),
        (employee, employee_),
        (admin, admin_),
    ):
        status = client_for(user).post(path, {}, format="json").status_code
        assert status == expected


def test_every_endpoint_rejects_visitors(client_for: ClientFor) -> None:
    """Covers endpoints added later, which the tables above do not know about."""
    public = {"api/schema/", "api/schema/swagger-ui/", "api/schema/redoc/"}
    public.add("api/checkout/stripe/webhook/")
    checked = 0
    for path in api_paths(get_resolver()):
        simple = path.replace("^", "").replace("$", "").replace("\\.", ".")
        if simple in public or "(?P" in simple or "<" in simple:
            continue
        assert client_for(None).get(f"/{simple}").status_code == 401, simple
        checked += 1
    assert checked > 25


class TestRoles:
    @pytest.mark.parametrize("path", ["me/", "{id}/"])
    def test_customer_cannot_promote_themselves(
        self, path: str, customer: User, client_for: ClientFor
    ) -> None:
        url = "/api/profile/profiles/" + path.format(id=customer.profile.pk)
        client_for(customer).patch(url, {"role": Profile.Role.ADMIN}, format="json")
        customer.profile.refresh_from_db()
        assert customer.profile.role == Profile.Role.USER

    def test_stale_edit_does_not_undo_a_demotion(
        self, employee: User, client_for: ClientFor
    ) -> None:
        """The request still holds the profile from before the role was taken away."""
        assert employee.profile.role == Profile.Role.EMPLOYEE
        Profile.objects.filter(user=employee).update(role=Profile.Role.USER)
        response = client_for(employee).patch(
            "/api/profile/profiles/me/", {"first_name": "New"}, format="json"
        )
        assert (response.status_code, response.data["first_name"]) == (200, "New")
        assert Profile.objects.get(user=employee).role == Profile.Role.USER

    def test_employee_cannot_change_anyone(
        self, employee: User, customer: User, client_for: ClientFor
    ) -> None:
        response = client_for(employee).patch(
            f"/api/profile/profiles/{customer.profile.pk}/",
            {"role": Profile.Role.ADMIN, "first_name": "Hacked"},
            format="json",
        )
        assert response.status_code == 404

    def test_admin_promotes_others_but_not_themselves(
        self, admin: User, customer: User, client_for: ClientFor
    ) -> None:
        client = client_for(admin)
        url = "/api/profile/profiles/{}/"
        promoted = client.patch(
            url.format(customer.profile.pk),
            {"role": Profile.Role.EMPLOYEE},
            format="json",
        )
        assert promoted.status_code == 200
        own = client.patch(
            url.format(admin.profile.pk), {"role": Profile.Role.USER}, format="json"
        )
        assert own.status_code == 400

    def test_only_admin_deletes_accounts(
        self, admin: User, customer: User, stranger: User, client_for: ClientFor
    ) -> None:
        url = f"/api/profile/profiles/{customer.profile.pk}/"
        assert client_for(customer).delete(url).status_code == 403
        assert client_for(stranger).delete(url).status_code == 403
        assert client_for(admin).delete(url).status_code == 204
        assert not User.objects.filter(pk=customer.pk).exists()

    def test_account_with_orders_is_kept(
        self,
        admin: User,
        shopper: Shopper,
        product: Product,
        buy: Callable[..., Order],
        client_for: ClientFor,
    ) -> None:
        buy(shopper, product)
        url = f"/api/profile/profiles/{shopper.user.profile.pk}/"
        response = client_for(admin).delete(url)
        assert response.status_code == 409
        assert response.data["code"] == "in_use"


class TestOwnership:
    def test_other_customers_records_are_invisible(
        self,
        shopper: Shopper,
        stranger: User,
        product: Product,
        buy: Callable[..., Order],
        client_for: ClientFor,
    ) -> None:
        order = buy(shopper, product)
        shopper.add(product)
        item = CartItem.objects.get()
        paths = [
            f"orders/{order.pk}/",
            f"payments/{order.payment_id}/",
            f"shipments/{order.shipment.pk}/",
            f"carts/{item.cart_id}/",
            f"items/{item.pk}/",
            f"invoices/download_by_order/?order_id={order.pk}",
        ]
        for path in paths:
            url = f"/api/checkout/{path}"
            assert shopper.client.get(url).status_code == 200, path
            assert client_for(stranger).get(url).status_code == 404, path
        for name in ("orders", "payments", "shipments"):
            data = client_for(stranger).get(f"/api/checkout/{name}/").data
            assert data["count"] == 0

    def test_address_belongs_to_its_owner(
        self,
        customer: User,
        stranger: User,
        employee: User,
        make_address: Callable[..., Address],
        client_for: ClientFor,
    ) -> None:
        address = make_address(customer)
        url = f"/api/profile/addresses/{address.pk}/"
        assert client_for(stranger).get(url).status_code == 404
        assert client_for(employee).get(url).status_code == 200
        change = {"city": "Changed"}
        for user in (stranger, employee):
            response = client_for(user).patch(url, change, format="json")
            assert response.status_code == 404
        planted = client_for(stranger).post(
            "/api/profile/addresses/",
            {
                "profile": customer.profile.pk,
                "address": "x",
                "city": "x",
                "postal_code": "1",
                "country": address.country_id,
            },
            format="json",
        )
        assert planted.status_code == 400

    def test_hidden_product_is_invisible_to_customers(
        self,
        customer: User,
        employee: User,
        make_product: Callable[..., Product],
        client_for: ClientFor,
    ) -> None:
        hidden = make_product(is_visible=False)
        url = f"/api/catalog/products/{hidden.pk}/"
        assert client_for(customer).get(url).status_code == 404
        assert client_for(employee).get(url).status_code == 200
        added = client_for(customer).post(
            "/api/checkout/items/", {"product_id": hidden.pk}, format="json"
        )
        assert added.status_code == 400

    def test_customer_sees_no_coupon_limits(
        self,
        shopper: Shopper,
        make_coupon: Callable[..., Coupon],
    ) -> None:
        coupon = make_coupon(max_uses=3)
        data = shopper.client.post(
            "/api/checkout/coupons/validate/", {"code": coupon.code}, format="json"
        ).data
        assert "max_uses" not in data["coupon"]
        assert "usage_count" not in data["coupon"]

    def test_preferences_are_changed_through_me(
        self, customer: User, client_for: ClientFor
    ) -> None:
        response = client_for(customer).patch(
            "/api/catalog/notifications/preferences/me/",
            {"stock_alerts_enabled": True},
            format="json",
        )
        assert response.status_code == 200
        assert NotificationPreference.objects.get().user == customer


class TestSessions:
    def sign_up(self, email: str = "new@example.com") -> Any:
        return APIClient().post(
            "/_allauth/app/v1/auth/signup",
            {"email": email, "password": "correct-horse-battery"},
            format="json",
        )

    def test_mobile_token_works_until_sign_out(self) -> None:
        signed_up = self.sign_up()
        assert signed_up.status_code == 200, signed_up.content
        token = signed_up.json()["meta"]["session_token"]
        client = APIClient(headers={"X-Session-Token": token})
        assert client.get("/api/profile/profiles/me/").status_code == 200

        client.delete("/_allauth/app/v1/auth/session")

        assert client.get("/api/profile/profiles/me/").status_code == 401

    def test_invalid_token_is_rejected(self) -> None:
        client = APIClient(headers={"X-Session-Token": "made-up"})
        assert client.get("/api/catalog/products/").status_code == 401

    def test_new_account_is_a_customer(self) -> None:
        self.sign_up()
        profile = Profile.objects.get(user__email="new@example.com")
        assert profile.role == Profile.Role.USER

    def test_password_guessing_is_limited(self, customer: User) -> None:
        def log_in(password: str) -> int:
            return (
                APIClient()
                .post(
                    "/_allauth/app/v1/auth/login",
                    {"email": customer.email, "password": password},
                    format="json",
                )
                .status_code
            )

        assert log_in("correct-horse-battery") == 200
        for number in range(10):
            assert log_in(f"wrong{number}") == 400
        assert log_in("correct-horse-battery") == 400, "locked for a while"

    def test_browser_session_needs_csrf_token(self, admin: User) -> None:
        client = APIClient(enforce_csrf_checks=True)
        client.force_login(admin)
        response = client.post(
            "/api/catalog/tags/", {"name": "X", "slug": "x"}, format="json"
        )
        assert response.status_code == 403


def test_only_admin_changes_invoice_templates(
    employee: User, client_for: ClientFor
) -> None:
    template = InvoiceTemplate.objects.get(is_default=True)
    response = client_for(employee).patch(
        f"/api/checkout/invoice-templates/{template.pk}/",
        {"content": "x"},
        format="json",
    )
    assert response.status_code == 403
