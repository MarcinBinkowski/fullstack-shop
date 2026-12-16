import logging
from datetime import timedelta

from celery import shared_task
from django.utils import timezone

from apps.checkout.models import Order, Payment
from apps.checkout.services.invoices import ensure_invoice
from apps.checkout.services.payments import close_unpaid_order
from apps.checkout.services.payments import refund_payment as send_refund
from apps.checkout.services.stripe_gateway import PaymentProviderError

logger = logging.getLogger(__name__)

BATCH_SIZE = 50
RETRY_AFTER = timedelta(minutes=5)


@shared_task(name="checkout.settle_expired_checkouts")
def settle_expired_checkouts() -> None:
    """Close orders whose payment time ran out, or place them if they were paid.

    An order whose payment is still processing at the bank stays reserved, and is
    checked again on the next run.
    """
    expired = (
        Order.objects.awaiting_payment()
        .filter(reserved_until__lt=timezone.now())
        .select_related("payment")
        .order_by("updated_at")[:BATCH_SIZE]
    )
    for order in expired:
        try:
            close_unpaid_order(order)
        except PaymentProviderError:
            logger.exception("Could not settle order %s", order.order_number)
        except Exception:
            # One broken order must not stop the others from being settled.
            logger.exception("Unexpected failure settling %s", order.order_number)
        Order.objects.awaiting_payment().filter(pk=order.pk).update(
            updated_at=timezone.now()
        )


@shared_task(name="checkout.refund_payment")
def refund_payment(payment_id: int) -> None:
    send_refund(payment_id)


@shared_task(name="checkout.retry_refunds")
def retry_refunds() -> None:
    """Send refunds whose task was lost, and follow those the bank is processing."""
    payment_ids = (
        Payment.objects.filter(
            status=Payment.PaymentStatus.REFUND_PENDING,
            updated_at__lt=timezone.now() - RETRY_AFTER,
        )
        .order_by("updated_at")
        .values_list("pk", flat=True)[:BATCH_SIZE]
    )
    for payment_id in payment_ids:
        try:
            send_refund(payment_id)
        except PaymentProviderError:
            logger.exception("Refund of payment %s failed, will retry", payment_id)
            Payment.objects.filter(pk=payment_id).update(updated_at=timezone.now())


@shared_task(name="checkout.create_invoice")
def create_invoice(order_id: int) -> None:
    ensure_invoice(Order.objects.placed().get(pk=order_id))


@shared_task(name="checkout.create_missing_invoices")
def create_missing_invoices() -> None:
    """Create invoices whose task was lost."""
    orders = (
        Order.objects.placed()
        .filter(invoice__isnull=True, placed_at__lt=timezone.now() - RETRY_AFTER)
        .prefetch_related("items")
        .order_by("placed_at")[:BATCH_SIZE]
    )
    for order in orders:
        ensure_invoice(order)
