"""Brings local state in line with Stripe.

The app's confirm call, webhooks and the periodic job all end up in `apply_intent`.
It can be called any number of times, in any order.
"""

import logging

from django.db import transaction
from django.utils import timezone

from apps.checkout.models import Order, Payment
from apps.checkout.services.orders import (
    lock_order,
    place_order,
    release_order,
    request_refund,
)
from apps.checkout.services.stripe_gateway import (
    Intent,
    RefundState,
    get_gateway,
    to_cents,
)

logger = logging.getLogger(__name__)

REFUNDING = {
    Payment.PaymentStatus.REFUND_PENDING,
    Payment.PaymentStatus.REFUNDED,
    Payment.PaymentStatus.REFUND_FAILED,
}
SETTLED = {Payment.PaymentStatus.COMPLETED, *REFUNDING}
REFUND_STATUS = {
    RefundState.SUCCEEDED: Payment.PaymentStatus.REFUNDED,
    RefundState.FAILED: Payment.PaymentStatus.REFUND_FAILED,
}


def sync_payment(intent_id: str) -> Order | None:
    """Fetch an intent from Stripe and apply it. Returns None for unknown intents."""
    return apply_intent(get_gateway().retrieve_intent(intent_id))


def apply_intent(intent: Intent) -> Order | None:
    order_id = (
        Order.objects.filter(payment__stripe_payment_intent_id=intent.id)
        .values_list("pk", flat=True)
        .first()
    )
    if order_id is None:
        logger.warning("No order belongs to payment intent %s", intent.id)
        return None

    with transaction.atomic():
        order, payment = lock_order(order_id)
        if payment is None or payment.status in SETTLED:
            return order

        if intent.status == "succeeded":
            _apply_success(order, payment, intent)
        elif intent.status == "canceled":
            if order.status == Order.OrderStatus.PENDING:
                release_order(order, payment)
        elif order.status == Order.OrderStatus.PENDING:
            payment.status = (
                Payment.PaymentStatus.PROCESSING
                if intent.status == "processing"
                else Payment.PaymentStatus.PENDING
            )
            payment.save(update_fields=["status", "updated_at"])
    return order


def _apply_success(order: Order, payment: Payment, intent: Intent) -> None:
    is_reserved = order.status == Order.OrderStatus.PENDING
    is_exact = (
        intent.amount_received == to_cents(order.total)
        and intent.currency == order.currency
    )
    if is_reserved and is_exact:
        place_order(order, payment)
        return
    logger.error(
        "Refunding payment %s: order %s is %s, received %s %s",
        payment.pk,
        order.order_number,
        order.status,
        intent.amount_received,
        intent.currency,
    )
    if is_reserved:
        release_order(order, payment)
    request_refund(payment)


def close_unpaid_order(order: Order) -> Order:
    """Release an unpaid order, or place it if it turns out to be paid.

    Stripe is asked first, so stock is only released once payment is impossible.
    """
    intent_id = order.payment.stripe_payment_intent_id if order.payment else None
    if intent_id:
        return apply_intent(get_gateway().cancel_intent(intent_id)) or order
    with transaction.atomic():
        locked, payment = lock_order(order.pk)
        if locked.status == Order.OrderStatus.PENDING and locked.placed_at is None:
            release_order(locked, payment)
    return locked


def refund_payment(payment_id: int) -> None:
    """Send a requested refund to Stripe, or check on one that was sent before."""
    payment = Payment.objects.filter(
        pk=payment_id, status=Payment.PaymentStatus.REFUND_PENDING
    ).first()
    if payment is None or not payment.stripe_payment_intent_id:
        return
    _record_refund(payment, get_gateway().refund(payment.stripe_payment_intent_id))


def sync_refund(intent_id: str) -> None:
    """Record news about a refund. A bank can still refuse one that had succeeded."""
    payment = Payment.objects.filter(
        stripe_payment_intent_id=intent_id, status__in=REFUNDING
    ).first()
    if payment is not None:
        _record_refund(payment, get_gateway().get_refund_state(intent_id))


def _record_refund(payment: Payment, state: RefundState) -> None:
    if state is RefundState.FAILED:
        logger.error("Refund of payment %s failed, return it by hand", payment.pk)
    Payment.objects.filter(pk=payment.pk, status__in=REFUNDING).update(
        status=REFUND_STATUS.get(state, Payment.PaymentStatus.REFUND_PENDING),
        updated_at=timezone.now(),
    )


def settle_unlinked_payment(payment: Payment) -> Intent:
    """Close a payment that has no order: refund it if paid, otherwise cancel it."""
    intent = get_gateway().cancel_intent(payment.stripe_payment_intent_id or "")
    if intent.status == "succeeded":
        with transaction.atomic():
            request_refund(payment)
    elif intent.status == "canceled":
        payment.status = Payment.PaymentStatus.CANCELED
        payment.save(update_fields=["status", "updated_at"])
    return intent
