"""State changes of an order. Every function here runs inside a transaction.

Rows are always locked in this order: cart, order, payment, coupon, products by id.
"""

import logging

from django.db import transaction
from django.utils import timezone

from apps.catalog.services.inventory import change_stock
from apps.checkout.models import (
    Cart,
    CartItem,
    CouponRedemption,
    Order,
    Payment,
    Shipment,
)
from shopdjango.after_commit import queue_after_commit
from shopdjango.exceptions import BusinessError

logger = logging.getLogger(__name__)


def lock_order(order_id: int) -> tuple[Order, Payment | None]:
    cart_id = Order.objects.values_list("cart_id", flat=True).get(pk=order_id)
    if cart_id is not None:
        Cart.objects.select_for_update().filter(pk=cart_id).first()
    order = Order.objects.select_for_update().get(pk=order_id)
    payment = (
        Payment.objects.select_for_update().get(pk=order.payment_id)
        if order.payment_id
        else None
    )
    return order, payment


def _return_stock(order: Order) -> None:
    for item in order.items.order_by("product_id"):
        change_stock(item.product_id, item.quantity)


def _remove_bought_items(order: Order) -> None:
    """Take what was bought out of the cart. Anything added since then stays."""
    cart = order.cart
    if cart is None or cart.status != Cart.CartStatus.ACTIVE:
        return
    bought = dict(order.items.values_list("product_id", "quantity"))
    for item in CartItem.objects.filter(cart=cart, product_id__in=bought):
        item.quantity -= bought[item.product_id]
        if item.quantity > 0:
            item.save(update_fields=["quantity", "updated_at"])
        else:
            item.delete()
    cart.applied_coupon = None
    if not cart.items.exists():
        cart.status = Cart.CartStatus.CONVERTED
    cart.save(update_fields=["applied_coupon", "status", "updated_at"])


def place_order(order: Order, payment: Payment | None) -> None:
    """Turn a locked, reserved order into a real one."""
    order.status = Order.OrderStatus.CONFIRMED
    order.placed_at = timezone.now()
    order.reserved_until = None
    order.save(update_fields=["status", "placed_at", "reserved_until", "updated_at"])
    if payment is not None:
        payment.status = Payment.PaymentStatus.COMPLETED
        payment.save(update_fields=["status", "updated_at"])
    Shipment.objects.create(order=order, shipping_address=order.full_address)
    _remove_bought_items(order)
    queue_after_commit("checkout.create_invoice", order.pk)
    logger.info("Order %s placed", order.order_number)


def release_order(order: Order, payment: Payment | None) -> None:
    """Cancel a locked, unpaid order and give back everything it held."""
    order.status = Order.OrderStatus.CANCELLED
    order.reserved_until = None
    order.save(update_fields=["status", "reserved_until", "updated_at"])
    if payment is not None and payment.status in {
        Payment.PaymentStatus.PENDING,
        Payment.PaymentStatus.PROCESSING,
    }:
        payment.status = Payment.PaymentStatus.CANCELED
        payment.save(update_fields=["status", "updated_at"])
    CouponRedemption.objects.filter(order=order).delete()
    _return_stock(order)
    logger.info("Reservation of order %s released", order.order_number)


def request_refund(payment: Payment) -> None:
    payment.status = Payment.PaymentStatus.REFUND_PENDING
    payment.save(update_fields=["status", "updated_at"])
    queue_after_commit("checkout.refund_payment", payment.pk)


def cancel_placed_order(order_id: int, actor_id: int) -> Order:
    """Cancel a paid order that has not shipped, return stock and refund it."""
    with transaction.atomic():
        order, payment = lock_order(order_id)
        if order.placed_at is None or order.status != Order.OrderStatus.CONFIRMED:
            raise BusinessError(
                "Only confirmed orders that have not shipped can be cancelled.",
                code="order_not_cancellable",
                status_code=409,
            )
        order.status = Order.OrderStatus.CANCELLED
        order.save(update_fields=["status", "updated_at"])
        CouponRedemption.objects.filter(order=order).delete()
        _return_stock(order)
        if payment is not None:
            request_refund(payment)
    logger.warning("Order %s cancelled by user %s", order.order_number, actor_id)
    return order
