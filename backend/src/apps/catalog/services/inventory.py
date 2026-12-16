"""Stock changes by a difference: sales, returns and deliveries.

Only the product form sets stock to a fixed number, under the same row lock.
"""

from django.db import transaction
from django.utils import timezone
from rest_framework import status

from apps.catalog.models.product import Product
from apps.catalog.services.alerts import announce_back_in_stock
from shopdjango.exceptions import BusinessError

# Far below what the database can hold, so that returned units always fit.
MAX_STOCK = 1_000_000_000


class InsufficientStock(BusinessError):
    """Stock would drop below zero."""

    status_code: int = status.HTTP_409_CONFLICT
    default_code = "insufficient_stock"

    def __init__(self, product: Product) -> None:
        super().__init__(f"Not enough stock for {product.name}.")


def change_stock(product_id: int, delta: int) -> Product:
    """Add `delta` units to a product under a row lock and return the product.

    Callers that change several products must do so in ascending id order.
    """
    with transaction.atomic():
        product = Product.objects.select_for_update().get(pk=product_id)
        previous = product.stock_quantity
        if previous + delta < 0:
            raise InsufficientStock(product)
        product.stock_quantity = previous + delta
        product.updated_at = timezone.now()
        Product.objects.filter(pk=product_id).update(
            stock_quantity=product.stock_quantity, updated_at=product.updated_at
        )
        if previous == 0 and product.stock_quantity > 0 and product.is_visible:
            announce_back_in_stock(product)
    return product


def receive_stock(product_id: int, delta: int) -> Product:
    """Apply a delivery, or a correction of one, within the stock limit."""
    with transaction.atomic():
        product = Product.objects.select_for_update().get(pk=product_id)
        if delta > 0 and product.stock_quantity + delta > MAX_STOCK:
            raise BusinessError(
                f"{product.name} cannot have more than {MAX_STOCK} in stock.",
                code="stock_too_high",
            )
        return change_stock(product_id, delta)
