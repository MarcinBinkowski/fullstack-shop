from decimal import Decimal

from django.contrib.auth.models import User
from django.db import models

from apps.common.models import TimestampedModel


class Cart(TimestampedModel):
    """Shopping cart model for users."""

    class CartStatus(models.TextChoices):
        ACTIVE = "active", "Active"
        CONVERTED = "converted", "Converted to Order"
        ABANDONED = "abandoned", "Abandoned"
        EXPIRED = "expired", "Expired"

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="carts",
        null=True,
        blank=True,
        help_text="User who owns this cart",
    )
    status = models.CharField(
        max_length=20,
        choices=CartStatus.choices,
        default=CartStatus.ACTIVE,
        help_text="Current status of the cart",
    )
    shipping_address = models.ForeignKey(
        "profile.Address",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="carts",
        help_text="Selected shipping address for this cart",
    )
    shipping_method = models.ForeignKey(
        "ShippingMethod",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="carts",
        help_text="Selected shipping method for this cart",
    )
    applied_coupon = models.ForeignKey(
        "Coupon",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="carts",
        help_text="Applied coupon to this cart",
    )

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "status"]),
            models.Index(fields=["status", "created_at"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["user"],
                condition=models.Q(status="active"),
                name="unique_active_cart_per_user",
            )
        ]

    def __str__(self) -> str:
        username = self.user.username if self.user else "Anonymous"
        return f"Cart {self.id} - {username} ({self.status})"

    @property
    def item_count(self) -> int:
        return sum(item.quantity for item in self.items.all())

    @property
    def subtotal(self) -> Decimal:
        return sum((item.total_price for item in self.items.all()), Decimal("0.00"))

    @property
    def shipping_cost(self) -> Decimal:
        return self.shipping_method.price if self.shipping_method else Decimal("0.00")

    @property
    def coupon_discount(self) -> Decimal:
        """Discount at current prices. It can never exceed the amount due."""
        if self.applied_coupon is None:
            return Decimal("0.00")
        return self.applied_coupon.discount_for(self.subtotal + self.shipping_cost)

    @property
    def total(self) -> Decimal:
        return self.subtotal + self.shipping_cost - self.coupon_discount

    @classmethod
    def get_or_create_active_cart(cls, user: User) -> "Cart":
        """Return the user's active cart. A database constraint allows only one."""
        cart, _ = cls.objects.get_or_create(user=user, status=cls.CartStatus.ACTIVE)
        return cart
