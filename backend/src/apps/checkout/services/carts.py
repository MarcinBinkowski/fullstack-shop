from django.contrib.auth.models import User
from django.db import transaction
from rest_framework.exceptions import NotFound

from apps.catalog.models import Product
from apps.checkout.models import Cart, CartItem
from shopdjango.exceptions import BusinessError

MAX_QUANTITY = 1000


def require_limit(quantity: int) -> None:
    if quantity > MAX_QUANTITY:
        raise BusinessError(
            f"You can order at most {MAX_QUANTITY} of one product.",
            code="invalid_quantity",
        )


def _require_stock(product: Product, quantity: int) -> None:
    if quantity > product.stock_quantity:
        raise BusinessError(
            f"Only {product.stock_quantity} of {product.name} available.",
            code="insufficient_stock",
            product_id=product.pk,
            product_name=product.name,
            requested_quantity=quantity,
            available_stock=product.stock_quantity,
        )


def add_item(user: User, product: Product, quantity: int) -> CartItem:
    """Put a product in the cart, or add to the quantity already there."""
    active = Cart.get_or_create_active_cart(user)
    with transaction.atomic():
        cart = (
            Cart.objects.select_for_update()
            .filter(pk=active.pk, status=Cart.CartStatus.ACTIVE)
            .first()
        )
        if cart is None:
            raise BusinessError(
                "Your cart was just ordered. Please try again.",
                code="cart_changed",
                status_code=409,
            )
        item = CartItem.objects.filter(cart=cart, product=product).first()
        if item is None:
            item = CartItem(cart=cart, product=product, quantity=0)
        item.quantity += quantity
        require_limit(item.quantity)
        _require_stock(product, item.quantity)
        item.save()
    return item


def change_quantity(
    item_id: int, *, delta: int = 0, quantity: int | None = None
) -> CartItem | None:
    """Change or set a quantity. At zero the item is removed and None returned.

    The cart is locked first, like everywhere else that changes it. By then another
    request may have removed the item, which is fine unless more of it is wanted.
    """
    with transaction.atomic():
        Cart.objects.select_for_update().filter(items=item_id).first()
        item = (
            CartItem.objects.select_for_update(of=("self",))
            .select_related("product")
            .filter(pk=item_id)
            .first()
        )
        if item is None:
            if delta < 0 or quantity == 0:
                return None
            raise NotFound
        wanted = quantity if quantity is not None else item.quantity + delta
        if wanted < 0:
            raise BusinessError(
                "The quantity cannot go below zero.", code="invalid_quantity"
            )
        if wanted == 0:
            item.delete()
            return None
        if wanted > item.quantity:
            require_limit(wanted)
            _require_stock(item.product, wanted)
        item.quantity = wanted
        item.save(update_fields=["quantity", "updated_at"])
    return item
