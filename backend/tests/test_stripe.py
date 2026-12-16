"""The Stripe gateway and webhook, with only the HTTP connection replaced."""

import hashlib
import hmac
import json
import time
from collections.abc import Callable, Iterator
from decimal import Decimal
from typing import Any
from urllib.parse import parse_qs, urlsplit

import pytest
import stripe
from django.urls import reverse
from pytest_django import Settings
from rest_framework.response import Response
from rest_framework.test import APIClient

from apps.catalog.models import Product
from apps.checkout.models import Order, Payment
from apps.checkout.services import stripe_gateway
from apps.checkout.services.stripe_gateway import (
    PaymentProviderError,
    RefundState,
    StripeGateway,
    get_gateway,
)
from tests.conftest import GATEWAY_METHODS, Shopper
from tests.fakes import FakeStripe

REAL_METHODS = {name: getattr(StripeGateway, name) for name in GATEWAY_METHODS}


class FakeConnection(stripe.HTTPClient):
    """Answers requests from a list and remembers them."""

    name = "fake"
    answers: list[tuple[int, dict[str, Any]]] = []
    requests: list[tuple[str, str, dict[str, str], dict[str, list[str]]]] = []

    def __init__(self, timeout: int) -> None:
        super().__init__()
        self.timeout = timeout

    def request(
        self,
        method: str,
        url: str,
        headers: Any,
        post_data: Any = None,
        **options: Any,
    ) -> tuple[str, int, dict[str, str]]:
        body = parse_qs(post_data or "")
        self.requests.append((method, urlsplit(url).path, dict(headers), body))
        status, answer = self.answers.pop(0)
        return json.dumps(answer), status, {"request-id": "req_1"}

    def close(self) -> None:
        pass


@pytest.fixture
def gateway(
    monkeypatch: pytest.MonkeyPatch, stripe_api: FakeStripe
) -> Iterator[StripeGateway]:
    for name, method in REAL_METHODS.items():
        monkeypatch.setattr(StripeGateway, name, method)
    monkeypatch.setattr(stripe, "RequestsClient", FakeConnection)
    FakeConnection.answers, FakeConnection.requests = [], []
    get_gateway.cache_clear()
    yield get_gateway()
    get_gateway.cache_clear()


def intent(status: str) -> dict[str, Any]:
    return {
        "id": "pi_1",
        "object": "payment_intent",
        "status": status,
        "amount": 1550,
        "amount_received": 1550 if status == "succeeded" else 0,
        "currency": "usd",
        "client_secret": "secret",
    }


def refunds(*items: tuple[int, str]) -> dict[str, Any]:
    return {
        "object": "list",
        "data": [
            {
                "id": f"re_{number}",
                "object": "refund",
                "amount": amount,
                "status": state,
            }
            for number, (amount, state) in enumerate(items)
        ],
    }


def error(code: str) -> dict[str, Any]:
    return {"error": {"type": "invalid_request_error", "code": code, "message": "No"}}


class TestGateway:
    def test_create_sends_cents_and_idempotency_key(
        self, gateway: StripeGateway
    ) -> None:
        FakeConnection.answers = [(200, intent("requires_payment_method"))]
        created = gateway.create_intent(
            amount=Decimal("15.50"), currency="usd", order_id=7, order_number="ORD-7"
        )
        assert (created.id, created.client_secret) == ("pi_1", "secret")
        method, path, headers, body = FakeConnection.requests[0]
        assert (method.lower(), path) == ("post", "/v1/payment_intents")
        assert headers["Idempotency-Key"] == "order-ORD-7"
        assert body["amount"] == ["1550"]
        assert body["metadata[order_id]"] == ["7"]

    def test_cancelling_a_paid_intent_returns_its_state(
        self, gateway: StripeGateway
    ) -> None:
        FakeConnection.answers = [
            (400, error("payment_intent_unexpected_state")),
            (200, intent("succeeded")),
        ]
        assert gateway.cancel_intent("pi_1").status == "succeeded"

    def test_refund_reports_what_the_bank_has_done(
        self, gateway: StripeGateway
    ) -> None:
        paid = (200, intent("succeeded"))
        FakeConnection.answers = [
            paid,
            (200, refunds()),
            (200, {"id": "re_0", "object": "refund"}),
            paid,
            (200, refunds((1550, "pending"))),
        ]
        assert gateway.refund("pi_1") is RefundState.PENDING
        sent = FakeConnection.requests[2]
        assert (sent[0].lower(), sent[1]) == ("post", "/v1/refunds")
        assert sent[2]["Idempotency-Key"] == "refund-pi_1"

    @pytest.mark.parametrize(
        ("made", "expected"),
        [
            ([(1550, "succeeded")], RefundState.SUCCEEDED),
            ([(1550, "requires_action")], RefundState.PENDING),
            ([(1550, "failed")], RefundState.FAILED),
            ([(1550, "succeeded"), (1550, "failed")], RefundState.SUCCEEDED),
            ([(500, "succeeded"), (1050, "pending")], RefundState.PENDING),
        ],
    )
    def test_refund_is_not_sent_again(
        self,
        made: list[tuple[int, str]],
        expected: RefundState,
        gateway: StripeGateway,
    ) -> None:
        FakeConnection.answers = [(200, intent("succeeded")), (200, refunds(*made))]
        assert gateway.refund("pi_1") is expected
        assert {request[0].lower() for request in FakeConnection.requests} == {"get"}

    def test_partial_refund_is_completed(self, gateway: StripeGateway) -> None:
        paid = (200, intent("succeeded"))
        FakeConnection.answers = [
            paid,
            (200, refunds((500, "succeeded"))),
            (200, {"id": "re_1", "object": "refund"}),
            paid,
            (200, refunds((1050, "succeeded"), (500, "succeeded"))),
        ]
        assert gateway.refund("pi_1") is RefundState.SUCCEEDED

    def test_errors_are_translated(self, gateway: StripeGateway) -> None:
        FakeConnection.answers = [(400, error("resource_missing"))] * 2
        with pytest.raises(PaymentProviderError):
            gateway.retrieve_intent("pi_1")
        with pytest.raises(PaymentProviderError):
            gateway.refund("pi_1")

    def test_has_a_timeout(self, gateway: StripeGateway) -> None:
        assert 0 < stripe_gateway.REQUEST_TIMEOUT_SECONDS <= 30


def send_webhook(
    intent_id: str,
    secret: str = "whsec_test",
    age: int = 0,
    kind: str = "payment_intent.succeeded",
) -> Response:
    payload = json.dumps(
        {
            "id": "evt_1",
            "object": "event",
            "type": kind,
            "data": {
                "object": {"id": "re_1", "payment_intent": intent_id}
                if kind.startswith("refund.")
                else {"id": intent_id, "object": "payment_intent"}
            },
        }
    )
    timestamp = int(time.time()) - age
    signature = hmac.new(
        secret.encode(), f"{timestamp}.{payload}".encode(), hashlib.sha256
    ).hexdigest()
    return APIClient(enforce_csrf_checks=True).post(
        reverse("checkout:stripe_webhook"),
        payload,
        content_type="application/json",
        headers={"Stripe-Signature": f"t={timestamp},v1={signature}"},
    )


@pytest.mark.django_db
class TestWebhook:
    def test_places_order_without_the_app(
        self, shopper: Shopper, product: Product, stripe_api: FakeStripe
    ) -> None:
        shopper.add(product)
        intent_id = shopper.checkout().data["payment_intent_id"]
        stripe_api.pay(intent_id)
        assert send_webhook(intent_id).status_code == 200
        assert send_webhook(intent_id).status_code == 200
        assert Order.objects.placed().count() == 1
        assert shopper.confirm(intent_id).status_code == 200

    def test_late_failure_event_does_not_undo_success(
        self, shopper: Shopper, product: Product, buy: Callable[..., Order]
    ) -> None:
        order = buy(shopper, product)
        assert order.payment is not None
        send_webhook(
            order.payment.stripe_payment_intent_id or "",
            kind="payment_intent.payment_failed",
        )
        order.refresh_from_db()
        assert order.status == Order.OrderStatus.CONFIRMED

    def test_bank_can_refuse_a_refund_later(
        self,
        shopper: Shopper,
        product: Product,
        buy: Callable[..., Order],
        stripe_api: FakeStripe,
    ) -> None:
        payment = buy(shopper, product).payment
        assert payment is not None
        intent_id = payment.stripe_payment_intent_id or ""
        assert send_webhook(intent_id, kind="refund.updated").status_code == 200
        payment.refresh_from_db()
        assert payment.status == Payment.PaymentStatus.COMPLETED

        Payment.objects.update(status=Payment.PaymentStatus.REFUNDED)
        stripe_api.refunds.append(intent_id)
        stripe_api.refund_state = RefundState.FAILED
        assert send_webhook(intent_id, kind="refund.failed").status_code == 200
        payment.refresh_from_db()
        assert payment.status == Payment.PaymentStatus.REFUND_FAILED

    def test_event_content_is_not_trusted(
        self, shopper: Shopper, product: Product
    ) -> None:
        """The event says paid, but Stripe itself says it is not."""
        shopper.add(product)
        intent_id = shopper.checkout().data["payment_intent_id"]
        assert send_webhook(intent_id).status_code == 200
        assert not Order.objects.placed().exists()

    def test_forged_or_replayed_events_are_rejected(self) -> None:
        assert send_webhook("pi_1", secret="wrong").status_code == 400
        assert send_webhook("pi_1", age=3600).status_code == 400
        url = reverse("checkout:stripe_webhook")
        assert APIClient().post(url, {}, format="json").status_code == 400

    def test_unset_secret_rejects_everything(self, settings: Settings) -> None:
        settings.STRIPE_WEBHOOK_SECRET = ""
        assert send_webhook("pi_1", secret="").status_code == 400

    def test_outage_asks_stripe_to_retry(self, stripe_api: FakeStripe) -> None:
        stripe_api.is_down = True
        assert send_webhook("pi_1").status_code == 503
