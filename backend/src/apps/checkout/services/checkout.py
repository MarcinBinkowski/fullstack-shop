"""Starts a checkout: fixes prices, reserves stock and prepares the payment."""

import hashlib
import logging
from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import prefetch_related_objects
from django.utils import timezone

from apps.catalog.models import Product
from apps.catalog.services.inventory import change_stock
from apps.checkout.models import (
    Cart,
    Coupon,
    CouponRedemption,
    Order,
    OrderItem,
    Payment,
    ShippingMethod,
)
from apps.checkout.services.carts import require_limit
from apps.checkout.services.coupons import find_coupon_problem
from apps.checkout.services.orders import place_order
from apps.checkout.services.payments import close_unpaid_order
from apps.checkout.services.stripe_gateway import (
    PaymentProviderError,
    get_gateway,
    to_cents,
)
from apps.profile.models import Address
from shopdjango.exceptions import BusinessError

logger = logging.getLogger(__name__)

PAYABLE = {"requires_payment_method", "requires_confirmation", "requires_action"}
MINIMUM_TIME_LEFT = timedelta(minutes=2)
PREPARATION_TIME = timedelta(minutes=1)
# The largest amount Stripe accepts for one payment.
MAX_ORDER_TOTAL = Decimal("999999.99")


@dataclass(frozen=True)
class CheckoutResult:
    order: Order
    client_secret: str | None


def start_checkout(
    user: User,
    address: Address,
    shipping_method: ShippingMethod,
    expected_total: Decimal | None = None,
) -> CheckoutResult:
    """Reserve the cart for payment.

    Calling this again with an unchanged cart continues the same payment. With a
    changed cart, the previous attempt is closed first.
    """
    missing = user.profile.get_missing_personal_fields()
    if missing:
        raise BusinessError(
            "Complete your profile before ordering.",
            code="profile_incomplete",
            missing_fields=missing,
        )

    cart = Cart.get_or_create_active_cart(user)
    cart.shipping_address = address
    cart.shipping_method = shipping_method
    cart.save(update_fields=["shipping_address", "shipping_method", "updated_at"])

    try:
        resumed = _resume_or_close_previous(user, cart)
        if resumed is not None:
            return resumed
        order = _reserve(cart.pk, address, shipping_method, expected_total)
        if order.payment is None:
            return CheckoutResult(order=order, client_secret=None)
        return _prepare_payment(order, order.payment)
    except PaymentProviderError as exc:
        logger.exception("Payment provider failed during checkout")
        raise BusinessError(
            "Payments are temporarily unavailable. Please try again.",
            code="payment_unavailable",
            status_code=503,
        ) from exc


def _resume_or_close_previous(user: User, cart: Cart) -> CheckoutResult | None:
    previous = (
        Order.objects.awaiting_payment()
        .select_related("payment")
        .filter(user=user)
        .first()
    )
    if previous is None:
        return None

    now = timezone.now()
    intent_id = previous.payment.stripe_payment_intent_id if previous.payment else None
    if intent_id is None and previous.created_at > now - PREPARATION_TIME:
        raise _checkout_in_progress()
    unchanged = previous.fingerprint == _fingerprint(cart)
    has_time = (
        previous.reserved_until is not None
        and previous.reserved_until > now + MINIMUM_TIME_LEFT
    )
    if intent_id and unchanged and has_time:
        intent = get_gateway().retrieve_intent(intent_id)
        if intent.status in PAYABLE:
            return CheckoutResult(order=previous, client_secret=intent.client_secret)

    closed = close_unpaid_order(previous)
    if closed.placed_at is not None:
        raise BusinessError(
            f"Your previous payment succeeded as order {closed.order_number}.",
            code="already_paid",
            status_code=409,
            order_number=closed.order_number,
        )
    if closed.status == Order.OrderStatus.PENDING:
        raise BusinessError(
            "Your previous payment is still being processed.",
            code="payment_processing",
            status_code=409,
        )
    return None


def _checkout_in_progress() -> BusinessError:
    return BusinessError(
        "Your checkout is already being prepared.",
        code="checkout_in_progress",
        status_code=409,
    )


def _fingerprint(cart: Cart) -> str:
    """Hash everything that determines what is bought, where it goes and the price."""
    prefetch_related_objects([cart], "items__product")
    lines = sorted(
        (item.product_id, item.quantity, str(item.unit_price))
        for item in cart.items.all()
    )
    address, method = cart.shipping_address, cart.shipping_method
    parts = [
        lines,
        (address.pk, address.updated_at.isoformat()) if address else None,
        (method.pk, str(method.price)) if method else None,
        cart.applied_coupon_id,
        str(cart.total),
    ]
    return hashlib.sha256(repr(parts).encode()).hexdigest()


def _lock_products(quantities: dict[int, int]) -> dict[int, Product]:
    """Lock the products of a cart and check that all of them can be bought."""
    products = {
        product.pk: product
        for product in Product.objects.select_for_update()
        .filter(pk__in=quantities)
        .order_by("pk")
    }
    unavailable = [
        {
            "product_id": product.pk,
            "product_name": product.name,
            "requested_quantity": quantities[product.pk],
            "available_stock": product.stock_quantity if product.is_visible else 0,
        }
        for product in products.values()
        if not product.is_visible or product.stock_quantity < quantities[product.pk]
    ]
    if unavailable:
        raise BusinessError(
            "Some items are no longer available in the requested quantity",
            code="items_unavailable",
            unavailable_items=unavailable,
        )
    return products


def _reserve(
    cart_id: int,
    address: Address,
    method: ShippingMethod,
    expected_total: Decimal | None,
) -> Order:
    """Create the unpaid order and take its stock and coupon use.

    The address and method come from this request, because a simultaneous one may
    have changed the cart since.
    """
    with transaction.atomic():
        cart = Cart.objects.select_for_update().get(pk=cart_id)
        cart.shipping_address, cart.shipping_method = address, method
        cart.save(update_fields=["shipping_address", "shipping_method", "updated_at"])
        user = cart.user
        quantities = dict(cart.items.values_list("product_id", "quantity"))
        if not quantities:
            raise BusinessError("Cart is empty", code="cart_empty", status_code=400)
        require_limit(max(quantities.values()))
        if user is None:
            raise BusinessError("This cart has no owner.")
        if method.price < 0:
            raise BusinessError(
                "This shipping method is not available.", code="shipping_unavailable"
            )
        if Order.objects.awaiting_payment().filter(user=user).exists():
            raise _checkout_in_progress()

        coupon = (
            Coupon.objects.select_for_update().get(pk=cart.applied_coupon_id)
            if cart.applied_coupon_id
            else None
        )
        if coupon is not None:
            problem = find_coupon_problem(coupon, user)
            if problem:
                raise BusinessError(problem, code="coupon_invalid")

        products = _lock_products(quantities)
        lines = [
            (product, quantities[product.pk], product.current_price)
            for product in products.values()
        ]
        subtotal = sum((price * count for _, count, price in lines), Decimal("0.00"))
        before_discount = subtotal + method.price
        if before_discount > MAX_ORDER_TOTAL:
            raise BusinessError(
                "This order is too large. Please split it.", code="total_too_high"
            )
        discount = coupon.discount_for(before_discount) if coupon else Decimal("0.00")
        total = before_discount - discount
        _check_total(total, expected_total)

        payment = Payment.objects.create(user=user, amount=total) if total > 0 else None
        order = Order.objects.create(
            user=user,
            cart=cart,
            payment=payment,
            fingerprint=_fingerprint(cart),
            reserved_until=timezone.now() + settings.CHECKOUT_RESERVATION,
            currency=settings.SHOP_CURRENCY,
            subtotal=subtotal,
            shipping_cost=method.price,
            coupon_discount=discount,
            total=total,
            buyer_first_name=user.profile.first_name,
            buyer_last_name=user.profile.last_name,
            buyer_email=user.email,
            buyer_phone=user.profile.phone_number,
            ship_address=address.address,
            ship_city=address.city,
            ship_postal_code=address.postal_code,
            ship_country=address.country.name,
            ship_country_code=address.country.code,
            shipping_method_name=method.name,
            courier_name=method.courier.name,
            coupon_code=coupon.code if coupon else "",
            shipping_address=address,
            shipping_method=method,
            applied_coupon=coupon,
        )
        if payment is not None:
            payment.description = f"Order {order.order_number}"
            payment.save(update_fields=["description", "updated_at"])
        OrderItem.objects.bulk_create(
            OrderItem(
                order=order,
                product=product,
                product_name=product.name,
                product_sku=product.sku,
                quantity=count,
                unit_price=price,
                total_price=price * count,
            )
            for product, count, price in lines
        )
        if coupon is not None:
            CouponRedemption.objects.create(
                user=user,
                coupon=coupon,
                order=order,
                discount_amount=discount,
                original_total=before_discount,
                final_total=total,
            )
        for product_id, count in sorted(quantities.items()):
            change_stock(product_id, -count)
        if payment is None:
            place_order(order, None)
    return order


def _check_total(total: Decimal, expected_total: Decimal | None) -> None:
    if expected_total is not None and expected_total != total:
        raise BusinessError(
            f"The price has changed. The new total is {total}.",
            code="price_changed",
            status_code=409,
            total=str(total),
        )
    if 0 < to_cents(total) < settings.MINIMUM_CHARGE_CENTS:
        raise BusinessError(
            "The total is too low to be charged.", code="total_below_minimum"
        )


def _prepare_payment(order: Order, payment: Payment) -> CheckoutResult:
    try:
        intent = get_gateway().create_intent(
            amount=order.total,
            currency=order.currency,
            order_id=order.pk,
            order_number=order.order_number,
        )
    except PaymentProviderError:
        close_unpaid_order(order)
        raise
    payment.stripe_payment_intent_id = intent.id
    payment.save(update_fields=["stripe_payment_intent_id", "updated_at"])
    return CheckoutResult(order=order, client_secret=intent.client_secret)
