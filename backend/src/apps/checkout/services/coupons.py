from django.contrib.auth.models import User
from django.utils import timezone

from apps.checkout.models import Cart, Coupon, CouponRedemption, Order
from shopdjango.exceptions import BusinessError


def find_coupon_problem(coupon: Coupon, user: User) -> str | None:
    """Return why a user cannot use a coupon now, or None if they can.

    A redemption held by the user's own unpaid order does not count against them,
    because starting checkout again replaces that order.
    """
    now = timezone.now()
    if now < coupon.valid_from:
        return f"Coupon '{coupon.code}' is not valid yet."
    if now > coupon.valid_until:
        return f"Coupon '{coupon.code}' has expired."

    redemptions = CouponRedemption.objects.filter(coupon=coupon).exclude(
        order__in=Order.objects.awaiting_payment().filter(user=user)
    )
    if coupon.max_uses is not None and redemptions.count() >= coupon.max_uses:
        return f"Coupon '{coupon.code}' has reached its usage limit."
    if redemptions.filter(user=user).count() >= coupon.max_uses_per_user:
        return f"You have already used coupon '{coupon.code}'."
    return None


def apply_coupon(user: User, code: str) -> Cart:
    coupon = Coupon.objects.filter(code=code).first()
    if coupon is None:
        raise BusinessError(
            "Invalid coupon code", code="coupon_not_found", status_code=404
        )
    problem = find_coupon_problem(coupon, user)
    if problem:
        raise BusinessError(problem, code="coupon_invalid")
    cart = Cart.get_or_create_active_cart(user)
    cart.applied_coupon = coupon
    cart.save(update_fields=["applied_coupon", "updated_at"])
    return cart


def remove_coupon(user: User) -> None:
    Cart.objects.filter(user=user, status=Cart.CartStatus.ACTIVE).update(
        applied_coupon=None, updated_at=timezone.now()
    )
