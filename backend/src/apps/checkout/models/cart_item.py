from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models

from apps.catalog.models import Product
from apps.common.models import TimestampedModel


class CartItem(TimestampedModel):
    """Individual item in a shopping cart."""

    cart = models.ForeignKey(
        "Cart",
        on_delete=models.CASCADE,
        related_name="items",
        help_text="Cart this item belongs to",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="cart_items",
        help_text="Product in the cart",
    )
    quantity = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1)],
        help_text="Quantity of this product in cart",
    )

    class Meta:
        ordering = ["created_at"]
        indexes = [
            models.Index(fields=["product", "quantity"]),
        ]
        unique_together = ["cart", "product"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(quantity__gt=0), name="cart_item_quantity_positive"
            )
        ]

    def __str__(self) -> str:
        return f"{self.quantity}x {self.product.name} in Cart {self.cart.id}"

    @property
    def unit_price(self) -> Decimal:
        """Carts always show today's price. Orders freeze it."""
        return self.product.current_price

    @property
    def total_price(self) -> Decimal:
        return self.unit_price * self.quantity
