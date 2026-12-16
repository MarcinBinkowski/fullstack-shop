from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from decimal import Decimal
from typing import Any

import pytest
from django.contrib.auth.models import User
from django.core.management import call_command
from django.db import connection
from django.utils import timezone
from pytest_django import DjangoCaptureOnCommitCallbacks
from rest_framework.response import Response
from rest_framework.test import APIClient

from apps.catalog.models import Product
from apps.checkout.models import (
    Cart,
    CartItem,
    Coupon,
    CouponRedemption,
    Invoice,
    Order,
    Payment,
    Shipment,
    ShippingMethod,
)
from apps.checkout.services import checkout as checkout_service
from apps.checkout.services.stripe_gateway import RefundState
from apps.checkout.tasks import (
    create_missing_invoices,
    retry_refunds,
    settle_expired_checkouts,
)
from apps.profile.models import Address
from shopdjango.celery import app
from tests.conftest import Shopper
from tests.fakes import FakeStripe, TaskQueue

pytestmark = pytest.mark.django_db


def stock_of(product: Product) -> int:
    return Product.objects.get(pk=product.pk).stock_quantity


def expire_reservations() -> None:
    Order.objects.awaiting_payment().update(
        reserved_until=timezone.now() - timedelta(minutes=1)
    )


def in_parallel(*calls: Callable[[], Any]) -> list[Any]:
    """Run calls at the same time, each on its own database connection."""

    def run(call: Callable[[], Any]) -> Any:
        try:
            return call()
        finally:
            connection.close()

    with ThreadPoolExecutor(len(calls)) as pool:
        return list(pool.map(run, calls))


class TestSuccessfulPurchase:
    def test_places_order_with_fixed_prices(
        self, shopper: Shopper, product: Product, stripe_api: FakeStripe
    ) -> None:
        shopper.add(product, 2)
        started = shopper.checkout()
        assert started.status_code == 200
        assert started.data["amount"] == "25.00"
        assert started.data["currency"] == "usd"
        assert started.data["requires_payment"] is True
        assert stock_of(product) == 8
        stripe_api.pay(started.data["payment_intent_id"])

        confirmed = shopper.confirm(started.data["payment_intent_id"])

        assert confirmed.status_code == 200
        order = Order.objects.get(order_number=confirmed.data["order_number"])
        assert order.status == Order.OrderStatus.CONFIRMED
        assert order.placed_at is not None
        assert (order.subtotal, order.shipping_cost, order.total) == (
            Decimal("20.00"),
            Decimal("5.00"),
            Decimal("25.00"),
        )
        assert order.buyer_email == shopper.user.email
        assert order.ship_city == "Warsaw"
        item = order.items.get()
        assert (item.product_name, item.quantity) == (product.name, 2)
        assert stock_of(product) == 8
        assert order.shipment.shipped_at is None
        assert shopper.cart.items.count() == 0

    def test_price_change_after_checkout_does_not_change_order(
        self, shopper: Shopper, product: Product, stripe_api: FakeStripe
    ) -> None:
        shopper.add(product)
        intent_id = shopper.checkout().data["payment_intent_id"]
        Product.objects.filter(pk=product.pk).update(
            name="Renamed", original_price=Decimal("99.00")
        )
        stripe_api.pay(intent_id)

        number = shopper.confirm(intent_id).data["order_number"]

        order = Order.objects.get(order_number=number)
        assert order.total == Decimal("15.00")
        assert order.items.get().product_name == product.name

    def test_items_added_while_paying_stay_in_cart(
        self,
        shopper: Shopper,
        make_product: Callable[..., Product],
        stripe_api: FakeStripe,
    ) -> None:
        bought, added = make_product(), make_product()
        shopper.add(bought)
        intent_id = shopper.checkout().data["payment_intent_id"]
        shopper.add(added)
        CartItem.objects.filter(product=bought).update(quantity=3)
        stripe_api.pay(intent_id)
        shopper.confirm(intent_id)

        left = dict(shopper.cart.items.values_list("product_id", "quantity"))
        assert left == {bought.pk: 2, added.pk: 1}

    def test_client_currency_is_ignored(
        self, shopper: Shopper, product: Product
    ) -> None:
        shopper.add(product)
        assert shopper.checkout(currency="jpy").data["currency"] == "usd"


class TestRepeatedCalls:
    def test_confirming_twice_creates_one_order(
        self,
        shopper: Shopper,
        product: Product,
        buy: Callable[..., Order],
    ) -> None:
        order = buy(shopper, product)
        assert order.payment is not None
        again = shopper.confirm(order.payment.stripe_payment_intent_id or "")
        assert again.status_code == 200
        assert again.data["order_number"] == order.order_number
        assert Order.objects.count() == 1
        assert stock_of(product) == 9

    def test_unchanged_checkout_continues_same_payment(
        self, shopper: Shopper, product: Product
    ) -> None:
        shopper.add(product)
        first, second = shopper.checkout(), shopper.checkout()
        assert first.data["payment_intent_id"] == second.data["payment_intent_id"]
        assert second.data["client_secret"]
        assert stock_of(product) == 9

    def test_changed_cart_replaces_payment_and_returns_stock(
        self, shopper: Shopper, product: Product, stripe_api: FakeStripe
    ) -> None:
        shopper.add(product)
        first = shopper.checkout().data["payment_intent_id"]
        CartItem.objects.update(quantity=3)
        second = shopper.checkout().data["payment_intent_id"]
        assert first != second
        assert stripe_api.intents[first].status == "canceled"
        assert stock_of(product) == 7

    def test_changed_cart_after_payment_reports_the_paid_order(
        self, shopper: Shopper, product: Product, stripe_api: FakeStripe
    ) -> None:
        shopper.add(product)
        intent_id = shopper.checkout().data["payment_intent_id"]
        stripe_api.pay(intent_id)
        CartItem.objects.update(quantity=3)

        response = shopper.checkout()

        assert response.status_code == 409
        assert response.data["code"] == "already_paid"
        order = Order.objects.get()
        assert response.data["order_number"] == order.order_number
        assert order.placed_at is not None
        assert shopper.cart.items.get().quantity == 2

    @pytest.mark.django_db(transaction=True)
    def test_simultaneous_confirmations_create_one_order(
        self,
        shopper: Shopper,
        product: Product,
        stripe_api: FakeStripe,
        tasks: TaskQueue,
    ) -> None:
        shopper.add(product, 2)
        intent_id = shopper.checkout().data["payment_intent_id"]
        stripe_api.pay(intent_id)

        responses = in_parallel(*[lambda: shopper.confirm(intent_id)] * 6)

        assert {response.status_code for response in responses} == {200}
        assert len({response.data["order_number"] for response in responses}) == 1
        assert Order.objects.count() == Shipment.objects.count() == 1
        assert stock_of(product) == 8
        assert tasks.names() == ["checkout.create_invoice"]

    def test_checkout_overtaken_by_another_is_not_duplicated(
        self, shopper: Shopper, product: Product, stripe_api: FakeStripe
    ) -> None:
        """A second request completes while the first cancels the old payment."""
        shopper.add(product)
        shopper.checkout()
        CartItem.objects.update(quantity=2)
        overtaking: list[Response] = []

        def overtake() -> None:
            stripe_api.before_cancel = None
            overtaking.append(shopper.checkout())

        stripe_api.before_cancel = overtake
        overtaken = shopper.checkout()

        assert overtaking[0].status_code == 200
        assert overtaken.status_code == 409
        assert overtaken.data["code"] == "checkout_in_progress"
        assert Order.objects.awaiting_payment().count() == 1
        assert stock_of(product) == 8

    @pytest.mark.django_db(transaction=True)
    def test_simultaneous_checkouts_reserve_once(
        self, shopper: Shopper, product: Product
    ) -> None:
        shopper.add(product)
        responses = in_parallel(*[shopper.checkout] * 5)
        assert {response.status_code for response in responses} <= {200, 409}
        assert Order.objects.awaiting_payment().count() == 1
        assert stock_of(product) == 9


class TestStock:
    def test_sold_out_item_is_reported(
        self, shopper: Shopper, product: Product
    ) -> None:
        shopper.add(product, 11)
        response = shopper.checkout()
        assert response.status_code == 422
        assert response.data["unavailable_items"] == [
            {
                "product_id": product.pk,
                "product_name": product.name,
                "requested_quantity": 11,
                "available_stock": 10,
            }
        ]
        assert not Order.objects.exists()

    def test_hidden_product_cannot_be_bought(
        self, shopper: Shopper, product: Product
    ) -> None:
        shopper.add(product)
        Product.objects.update(is_visible=False)
        assert shopper.checkout().data["code"] == "items_unavailable"

    @pytest.mark.django_db(transaction=True)
    def test_last_item_is_sold_to_one_customer(
        self,
        make_shopper: Callable[[], Shopper],
        make_product: Callable[..., Product],
    ) -> None:
        last = make_product(stock_quantity=1)
        shoppers = [make_shopper() for _ in range(5)]
        for shopper in shoppers:
            shopper.add(last)

        responses = in_parallel(*[shopper.checkout for shopper in shoppers])

        codes = sorted(response.status_code for response in responses)
        assert codes == [200, 422, 422, 422, 422]
        assert stock_of(last) == 0

    @pytest.mark.django_db(transaction=True)
    def test_opposite_product_order_does_not_deadlock(
        self,
        make_shopper: Callable[[], Shopper],
        make_product: Callable[..., Product],
    ) -> None:
        one, two = make_product(), make_product()
        shoppers = [make_shopper() for _ in range(6)]
        for index, shopper in enumerate(shoppers):
            for item in (one, two) if index % 2 else (two, one):
                shopper.add(item)
        responses = in_parallel(*[shopper.checkout for shopper in shoppers])
        assert {response.status_code for response in responses} == {200}
        assert (stock_of(one), stock_of(two)) == (4, 4)

    def test_abandoned_checkout_returns_stock_and_coupon(
        self,
        shopper: Shopper,
        product: Product,
        make_coupon: Callable[..., Coupon],
        stripe_api: FakeStripe,
    ) -> None:
        shopper.add(product, 2)
        Cart.objects.update(applied_coupon=make_coupon())
        intent_id = shopper.checkout().data["payment_intent_id"]
        assert CouponRedemption.objects.count() == 1

        settle_expired_checkouts()
        assert stock_of(product) == 8, "still reserved"

        expire_reservations()
        settle_expired_checkouts()
        assert stock_of(product) == 10
        assert not CouponRedemption.objects.exists()
        assert stripe_api.intents[intent_id].status == "canceled"
        assert Payment.objects.get().status == Payment.PaymentStatus.CANCELED

    def test_expired_but_paid_order_is_placed(
        self, shopper: Shopper, product: Product, stripe_api: FakeStripe
    ) -> None:
        shopper.add(product)
        stripe_api.pay(shopper.checkout().data["payment_intent_id"])
        expire_reservations()
        settle_expired_checkouts()
        assert Order.objects.get().status == Order.OrderStatus.CONFIRMED
        assert stock_of(product) == 9

    def test_processing_payment_keeps_reservation(
        self, shopper: Shopper, product: Product, stripe_api: FakeStripe
    ) -> None:
        shopper.add(product)
        intent_id = shopper.checkout().data["payment_intent_id"]
        stripe_api.set_status(intent_id, "processing")
        expire_reservations()
        settle_expired_checkouts()
        assert stock_of(product) == 9
        response = shopper.confirm(intent_id)
        assert response.status_code == 202
        assert response.data["success"] is False

    def test_stock_stays_reserved_while_stripe_is_down(
        self, shopper: Shopper, product: Product, stripe_api: FakeStripe
    ) -> None:
        shopper.add(product)
        shopper.checkout()
        expire_reservations()
        stripe_api.is_down = True
        settle_expired_checkouts()
        assert stock_of(product) == 9


class TestRefunds:
    def test_payment_after_release_is_refunded_once(
        self,
        shopper: Shopper,
        product: Product,
        stripe_api: FakeStripe,
        django_capture_on_commit_callbacks: DjangoCaptureOnCommitCallbacks,
        tasks: TaskQueue,
    ) -> None:
        shopper.add(product)
        intent_id = shopper.checkout().data["payment_intent_id"]
        expire_reservations()
        settle_expired_checkouts()
        stripe_api.pay(intent_id)

        with django_capture_on_commit_callbacks(execute=True):
            response = shopper.confirm(intent_id)
        assert response.status_code == 409
        assert response.data["code"] == "payment_refunded"
        tasks.run_all()
        shopper.confirm(intent_id)
        assert stripe_api.refunds == [intent_id]
        assert Payment.objects.get().status == Payment.PaymentStatus.REFUNDED
        assert stock_of(product) == 10
        assert not Order.objects.placed().exists()

    def test_wrong_amount_is_refunded(
        self, shopper: Shopper, product: Product, stripe_api: FakeStripe
    ) -> None:
        shopper.add(product)
        intent_id = shopper.checkout().data["payment_intent_id"]
        stripe_api.pay(intent_id, cents=1)
        assert shopper.confirm(intent_id).data["code"] == "payment_refunded"
        assert stock_of(product) == 10

    def test_failed_refund_is_retried(
        self, shopper: Shopper, product: Product, stripe_api: FakeStripe
    ) -> None:
        shopper.add(product)
        intent_id = shopper.checkout().data["payment_intent_id"]
        stripe_api.pay(intent_id, cents=1)
        shopper.confirm(intent_id)
        an_hour_ago = timezone.now() - timedelta(hours=1)
        Payment.objects.update(updated_at=an_hour_ago)
        stripe_api.is_down = True
        retry_refunds()
        assert Payment.objects.get().status == Payment.PaymentStatus.REFUND_PENDING

        stripe_api.is_down = False
        Payment.objects.update(updated_at=an_hour_ago)
        retry_refunds()
        assert Payment.objects.get().status == Payment.PaymentStatus.REFUNDED
        assert stripe_api.refunds == [intent_id]

    def test_refund_is_finished_only_when_the_bank_agrees(
        self, shopper: Shopper, product: Product, stripe_api: FakeStripe
    ) -> None:
        shopper.add(product)
        intent_id = shopper.checkout().data["payment_intent_id"]
        stripe_api.pay(intent_id, cents=1)
        shopper.confirm(intent_id)

        for state, expected in (
            (RefundState.PENDING, Payment.PaymentStatus.REFUND_PENDING),
            (RefundState.FAILED, Payment.PaymentStatus.REFUND_FAILED),
        ):
            Payment.objects.update(updated_at=timezone.now() - timedelta(hours=1))
            stripe_api.refund_state = state
            retry_refunds()
            assert Payment.objects.get().status == expected
        assert stripe_api.refunds == [intent_id]

    def test_old_payments_without_order_are_settled(
        self, customer: User, stripe_api: FakeStripe
    ) -> None:
        for name in ("paid", "open", "kept"):
            stripe_api.create_intent(
                amount=Decimal("9.00"), currency="usd", order_id=0, order_number=name
            )
            Payment.objects.create(
                user=customer,
                amount=Decimal("9.00"),
                stripe_payment_intent_id=f"pi_{name}",
            )
        stripe_api.pay("pi_paid")
        stripe_api.pay("pi_kept")
        named = Payment.objects.exclude(stripe_payment_intent_id="pi_kept")

        call_command("settle_old_payments")
        statuses = Payment.objects.values_list("stripe_payment_intent_id", "status")
        assert dict(statuses) == dict.fromkeys(
            ("pi_paid", "pi_open", "pi_kept"), "pending"
        )

        call_command("settle_old_payments", apply=[payment.pk for payment in named])
        assert dict(statuses.all()) == {
            "pi_paid": "refund_pending",
            "pi_open": "canceled",
            "pi_kept": "pending",
        }

    def test_admin_cancels_unshipped_order(
        self,
        shopper: Shopper,
        product: Product,
        buy: Callable[..., Order],
        admin: User,
        employee: User,
        client_for: Callable[[User | None], APIClient],
        django_capture_on_commit_callbacks: DjangoCaptureOnCommitCallbacks,
        tasks: TaskQueue,
        stripe_api: FakeStripe,
    ) -> None:
        order = buy(shopper, product, 3)
        url = f"/api/checkout/orders/{order.pk}/cancel/"
        assert shopper.client.post(url).status_code == 403
        assert client_for(employee).post(url).status_code == 403
        with django_capture_on_commit_callbacks(execute=True):
            response = client_for(admin).post(url)
        assert response.status_code == 200
        assert response.data["status"] == "cancelled"
        tasks.run_all()
        assert stock_of(product) == 10
        assert len(stripe_api.refunds) == 1
        assert client_for(admin).post(url).status_code == 409
        assert stock_of(product) == 10

    def test_shipped_order_cannot_be_cancelled(
        self,
        shopper: Shopper,
        product: Product,
        buy: Callable[..., Order],
        admin: User,
        client_for: Callable[[User | None], APIClient],
    ) -> None:
        order = buy(shopper, product)
        Shipment.objects.filter(order=order).update(shipped_at=timezone.now())
        response = client_for(admin).post(f"/api/checkout/orders/{order.pk}/cancel/")
        assert response.status_code == 409


class TestFailures:
    def test_stripe_outage_releases_reservation(
        self, shopper: Shopper, product: Product, stripe_api: FakeStripe
    ) -> None:
        shopper.add(product)
        stripe_api.is_down = True
        response = shopper.checkout()
        assert response.status_code == 503
        assert response.data["code"] == "payment_unavailable"
        assert stock_of(product) == 10
        stripe_api.is_down = False
        assert shopper.checkout().status_code == 200

    def test_confirm_during_outage_can_be_repeated(
        self, shopper: Shopper, product: Product, stripe_api: FakeStripe
    ) -> None:
        shopper.add(product)
        intent_id = shopper.checkout().data["payment_intent_id"]
        stripe_api.pay(intent_id)
        stripe_api.is_down = True
        assert shopper.confirm(intent_id).status_code == 503
        stripe_api.is_down = False
        assert shopper.confirm(intent_id).status_code == 200

    def test_unpaid_intent_does_not_create_order(
        self, shopper: Shopper, product: Product
    ) -> None:
        shopper.add(product)
        intent_id = shopper.checkout().data["payment_intent_id"]
        response = shopper.confirm(intent_id)
        assert response.status_code == 409
        assert response.data["code"] == "payment_incomplete"
        assert shopper.client.get("/api/checkout/orders/").data["count"] == 0

    def test_other_customers_payment_is_not_found(
        self,
        make_shopper: Callable[[], Shopper],
        product: Product,
        stripe_api: FakeStripe,
    ) -> None:
        owner, thief = make_shopper(), make_shopper()
        owner.add(product)
        intent_id = owner.checkout().data["payment_intent_id"]
        stripe_api.pay(intent_id)
        assert thief.confirm(intent_id).status_code == 404

    def test_other_customers_address_is_not_found(
        self, make_shopper: Callable[[], Shopper], product: Product
    ) -> None:
        owner, thief = make_shopper(), make_shopper()
        thief.add(product)
        thief.address = owner.address
        assert thief.checkout().status_code == 404

    def test_simultaneous_checkout_cannot_change_the_address(
        self,
        shopper: Shopper,
        product: Product,
        make_address: Callable[..., Address],
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Another request saves its own address just before the stock is reserved."""
        shopper.add(product)
        work = make_address(shopper.user, address="2 Work Street", is_default=False)
        resume = checkout_service._resume_or_close_previous

        def overtaken(user: User, cart: Cart) -> Any:
            result = resume(user, cart)
            Cart.objects.update(shipping_address=work)
            return result

        # The moment between two statements cannot be reached through the API.
        monkeypatch.setattr(checkout_service, "_resume_or_close_previous", overtaken)
        assert shopper.checkout().status_code == 200
        assert Order.objects.get().ship_address == "1 Main Street"

    def test_negative_shipping_price_is_refused(
        self,
        shopper: Shopper,
        make_product: Callable[..., Product],
    ) -> None:
        """Old rows may still have one, although new ones are rejected."""
        shopper.add(make_product(price=Decimal("0.50"), original_price=Decimal("0.50")))
        with connection.cursor() as cursor:
            cursor.execute("SET CONSTRAINTS ALL IMMEDIATE")
            cursor.execute(
                "ALTER TABLE checkout_shippingmethod "
                "DROP CONSTRAINT shipping_price_not_negative"
            )
        ShippingMethod.objects.update(price=Decimal("-1.00"))
        assert shopper.checkout().data["code"] == "shipping_unavailable"
        assert not Order.objects.exists()

    def test_empty_cart(self, shopper: Shopper) -> None:
        assert shopper.checkout().data["code"] == "cart_empty"

    def test_incomplete_profile(self, shopper: Shopper, product: Product) -> None:
        shopper.add(product)
        shopper.user.profile.phone_number = ""
        shopper.user.profile.save()
        response = shopper.checkout()
        assert response.data["code"] == "profile_incomplete"
        assert response.data["missing_fields"] == ["Phone Number"]

    def test_stale_total_is_rejected(self, shopper: Shopper, product: Product) -> None:
        shopper.add(product)
        response = shopper.checkout(expected_total="1.00")
        assert response.status_code == 409
        assert response.data["code"] == "price_changed"
        assert response.data["total"] == "15.00"
        assert stock_of(product) == 10
        assert shopper.checkout(expected_total="15.00").status_code == 200


class TestCoupons:
    def test_free_order_needs_no_payment(
        self, shopper: Shopper, product: Product, make_coupon: Callable[..., Coupon]
    ) -> None:
        shopper.add(product)
        coupon = make_coupon(discount_amount=Decimal("100.00"))
        applied = shopper.client.post(
            "/api/checkout/coupons/validate/", {"code": coupon.code}, format="json"
        )
        assert applied.data["applied_discount"] == "10.00"
        assert applied.data["cart_total"] == "0.00"
        response = shopper.checkout()
        assert response.data["requires_payment"] is False
        assert response.data["payment_intent_id"] is None
        order = Order.objects.get()
        assert order.status == Order.OrderStatus.CONFIRMED
        assert order.total == 0

    @pytest.mark.django_db(transaction=True)
    def test_paid_order_survives_queue_outage(
        self,
        shopper: Shopper,
        product: Product,
        make_coupon: Callable[..., Coupon],
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        def unavailable(*args: Any, **kwargs: Any) -> None:
            raise ConnectionError("queue is down")

        monkeypatch.setattr(app, "send_task", unavailable)
        shopper.add(product)
        Cart.objects.update(
            applied_coupon=make_coupon(discount_amount=Decimal("100.00"))
        )
        assert shopper.checkout().status_code == 200
        assert not Invoice.objects.exists()
        Order.objects.update(placed_at=timezone.now() - timedelta(minutes=10))
        create_missing_invoices()
        assert Invoice.objects.filter(order=Order.objects.get()).exists()

    def test_total_below_stripe_minimum(
        self, shopper: Shopper, product: Product, make_coupon: Callable[..., Coupon]
    ) -> None:
        shopper.add(product)
        Cart.objects.update(
            applied_coupon=make_coupon(discount_amount=Decimal("14.90"))
        )
        assert shopper.checkout().data["code"] == "total_below_minimum"

    def test_coupon_that_expired_in_cart_is_rejected(
        self, shopper: Shopper, product: Product, make_coupon: Callable[..., Coupon]
    ) -> None:
        shopper.add(product)
        expired = make_coupon(valid_until=timezone.now() - timedelta(minutes=1))
        Cart.objects.update(applied_coupon=expired)
        assert shopper.checkout().data["code"] == "coupon_invalid"

    def test_coupon_is_used_once_per_customer(
        self,
        shopper: Shopper,
        product: Product,
        make_coupon: Callable[..., Coupon],
        buy: Callable[..., Order],
    ) -> None:
        coupon = make_coupon()
        shopper.add(product)
        CartItem.objects.all().delete()
        Cart.objects.update(applied_coupon=coupon)
        assert buy(shopper, product).coupon_discount == Decimal("5.00")
        response = shopper.client.post(
            "/api/checkout/coupons/validate/", {"code": coupon.code}, format="json"
        )
        assert response.status_code == 422

    @pytest.mark.django_db(transaction=True)
    def test_last_coupon_use_goes_to_one_customer(
        self,
        make_shopper: Callable[[], Shopper],
        product: Product,
        make_coupon: Callable[..., Coupon],
    ) -> None:
        coupon = make_coupon(max_uses=1)
        shoppers = [make_shopper() for _ in range(4)]
        for shopper in shoppers:
            shopper.add(product)
        Cart.objects.update(applied_coupon=coupon)
        responses = in_parallel(*[shopper.checkout for shopper in shoppers])
        codes = sorted(response.status_code for response in responses)
        assert codes == [200, 422, 422, 422]

    def test_guessing_codes_is_throttled(self, shopper: Shopper) -> None:
        codes = [
            shopper.client.post(
                "/api/checkout/coupons/validate/", {"code": f"GUESS{i}"}, format="json"
            ).status_code
            for i in range(31)
        ]
        assert codes[0] == 404
        assert codes[-1] == 429


def test_invoice_is_created_for_placed_order(
    shopper: Shopper,
    product: Product,
    stripe_api: FakeStripe,
    django_capture_on_commit_callbacks: DjangoCaptureOnCommitCallbacks,
    tasks: TaskQueue,
) -> None:
    shopper.add(product)
    intent_id = shopper.checkout().data["payment_intent_id"]
    stripe_api.pay(intent_id)
    with django_capture_on_commit_callbacks(execute=True):
        shopper.confirm(intent_id)
    tasks.run_all()
    assert product.name in Invoice.objects.get().html_content
