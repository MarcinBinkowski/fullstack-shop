"""In-memory stand-ins for the services outside the shop."""

from collections.abc import Callable
from dataclasses import dataclass, field, replace
from decimal import Decimal
from typing import Any

from apps.checkout.services.stripe_gateway import (
    Intent,
    PaymentProviderError,
    RefundState,
    to_cents,
)
from shopdjango.celery import app


@dataclass
class FakeStripe:
    """Keeps intents like Stripe does, including its idempotency."""

    intents: dict[str, Intent] = field(default_factory=dict)
    refunds: list[str] = field(default_factory=list)
    refund_state: RefundState = RefundState.SUCCEEDED
    is_down: bool = False
    before_cancel: Callable[[], None] | None = None

    def _require_up(self) -> None:
        if self.is_down:
            raise PaymentProviderError("Stripe is down")

    def create_intent(
        self, *, amount: Decimal, currency: str, order_id: int, order_number: str
    ) -> Intent:
        self._require_up()
        intent_id = f"pi_{order_number}"
        return self.intents.setdefault(
            intent_id,
            Intent(
                id=intent_id,
                status="requires_payment_method",
                amount_received=0,
                currency=currency,
                client_secret=f"{intent_id}_secret_{to_cents(amount)}",
            ),
        )

    def retrieve_intent(self, intent_id: str) -> Intent:
        self._require_up()
        return self.intents[intent_id]

    def cancel_intent(self, intent_id: str) -> Intent:
        self._require_up()
        if self.before_cancel is not None:
            self.before_cancel()
        if self.intents[intent_id].status not in {"succeeded", "processing"}:
            self.set_status(intent_id, "canceled")
        return self.intents[intent_id]

    def get_refund_state(self, intent_id: str) -> RefundState:
        self._require_up()
        return self.refund_state if intent_id in self.refunds else RefundState.NONE

    def refund(self, intent_id: str) -> RefundState:
        self._require_up()
        if intent_id not in self.refunds:
            self.refunds.append(intent_id)
        return self.refund_state

    def set_status(self, intent_id: str, status: str) -> None:
        self.intents[intent_id] = replace(self.intents[intent_id], status=status)

    def pay(self, intent_id: str, cents: int | None = None) -> None:
        """The customer pays, by default exactly what was asked."""
        intent = self.intents[intent_id]
        asked = int((intent.client_secret or "0").rsplit("_", 1)[1])
        self.intents[intent_id] = replace(
            intent,
            status="succeeded",
            amount_received=asked if cents is None else cents,
        )


@dataclass
class TaskQueue:
    """Records queued Celery tasks, and runs them on request."""

    queued: list[tuple[str, tuple[Any, ...]]] = field(default_factory=list)

    def send(
        self,
        name: str,
        args: tuple[Any, ...] = (),
        kwargs: dict[str, Any] | None = None,
        **options: Any,
    ) -> None:
        assert not kwargs, "Tasks are queued with positional arguments only"
        self.queued.append((name, tuple(args)))

    def names(self) -> list[str]:
        return [name for name, _ in self.queued]

    def run_all(self) -> None:
        while self.queued:
            name, args = self.queued.pop(0)
            app.tasks[name](*args)
