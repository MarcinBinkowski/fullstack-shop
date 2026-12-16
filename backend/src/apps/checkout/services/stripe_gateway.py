"""The only module that talks to Stripe."""

from dataclasses import dataclass
from decimal import Decimal
from enum import Enum
from functools import lru_cache

import stripe
from django.conf import settings

REQUEST_TIMEOUT_SECONDS = 15


class PaymentProviderError(Exception):
    """Stripe could not be reached or refused the request."""


class InvalidWebhook(Exception):
    """The webhook body or signature is not genuine."""


@dataclass(frozen=True)
class Intent:
    """The parts of a Stripe PaymentIntent that the shop relies on."""

    id: str
    status: str
    amount_received: int
    currency: str
    client_secret: str | None


class RefundState(Enum):
    """How far the return of a whole payment has come."""

    NONE = "none"
    PENDING = "pending"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


@dataclass(frozen=True)
class WebhookEvent:
    type: str
    intent_id: str | None


def to_cents(amount: Decimal) -> int:
    return int((amount * 100).to_integral_exact())


def _to_intent(source: stripe.PaymentIntent) -> Intent:
    return Intent(
        id=source.id,
        status=source.status,
        amount_received=source.amount_received,
        currency=source.currency,
        client_secret=source.client_secret,
    )


class StripeGateway:
    def __init__(self) -> None:
        self._client = stripe.StripeClient(
            settings.STRIPE_SECRET_KEY,
            max_network_retries=2,
            http_client=stripe.RequestsClient(timeout=REQUEST_TIMEOUT_SECONDS),
        )

    def create_intent(
        self, *, amount: Decimal, currency: str, order_id: int, order_number: str
    ) -> Intent:
        """Create the intent of an order. Repeating the call returns the same one."""
        try:
            return _to_intent(
                self._client.payment_intents.create(
                    params={
                        "amount": to_cents(amount),
                        "currency": currency,
                        "automatic_payment_methods": {"enabled": True},
                        "description": f"Order {order_number}",
                        "metadata": {
                            "order_id": str(order_id),
                            "order_number": order_number,
                        },
                    },
                    options={"idempotency_key": f"order-{order_number}"},
                )
            )
        except stripe.StripeError as exc:
            raise PaymentProviderError(str(exc)) from exc

    def retrieve_intent(self, intent_id: str) -> Intent:
        try:
            return _to_intent(self._client.payment_intents.retrieve(intent_id))
        except stripe.StripeError as exc:
            raise PaymentProviderError(str(exc)) from exc

    def cancel_intent(self, intent_id: str) -> Intent:
        """Cancel an intent. If it can no longer be cancelled, return its state."""
        try:
            return _to_intent(self._client.payment_intents.cancel(intent_id))
        except stripe.InvalidRequestError:
            return self.retrieve_intent(intent_id)
        except stripe.StripeError as exc:
            raise PaymentProviderError(str(exc)) from exc

    def get_refund_state(self, intent_id: str) -> RefundState:
        """Tell whether the money went back, including refunds made in the dashboard."""
        try:
            received = self._client.payment_intents.retrieve(intent_id).amount_received
            refunds = self._client.refunds.list(
                params={"payment_intent": intent_id, "limit": 100}
            ).data
        except stripe.StripeError as exc:
            raise PaymentProviderError(str(exc)) from exc
        live = [item for item in refunds if item.status not in {"failed", "canceled"}]
        if live and sum(item.amount for item in live) >= received:
            is_done = all(item.status == "succeeded" for item in live)
            return RefundState.SUCCEEDED if is_done else RefundState.PENDING
        return RefundState.FAILED if len(live) < len(refunds) else RefundState.NONE

    def refund(self, intent_id: str) -> RefundState:
        """Refund what is left of a payment. Repeating the call refunds only once.

        A refund that failed is not repeated, because the bank has refused it.
        """
        state = self.get_refund_state(intent_id)
        if state is not RefundState.NONE:
            return state
        try:
            self._client.refunds.create(
                params={"payment_intent": intent_id},
                options={"idempotency_key": f"refund-{intent_id}"},
            )
        except stripe.StripeError as exc:
            raise PaymentProviderError(str(exc)) from exc
        return self.get_refund_state(intent_id)

    def parse_webhook(self, payload: bytes, signature: str) -> WebhookEvent:
        """Verify the signature of a webhook and return what it is about."""
        if not settings.STRIPE_WEBHOOK_SECRET:
            raise InvalidWebhook("STRIPE_WEBHOOK_SECRET is not set")
        try:
            event = self._client.construct_event(
                payload, signature, settings.STRIPE_WEBHOOK_SECRET
            )
        except (ValueError, stripe.SignatureVerificationError) as exc:
            raise InvalidWebhook from exc
        source = event.data.object
        key = "payment_intent" if event.type.startswith("refund.") else "id"
        return WebhookEvent(type=event.type, intent_id=source.get(key))


@lru_cache(maxsize=1)
def get_gateway() -> StripeGateway:
    return StripeGateway()
