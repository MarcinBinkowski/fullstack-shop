import uuid
from decimal import Decimal
from typing import Any, Self

from django.contrib.auth.models import User
from django.db import models

from apps.common.models import TimestampedModel


class OrderQuerySet(models.QuerySet["Order"]):
    def placed(self) -> Self:
        """Orders that were paid for, including those cancelled later."""
        return self.filter(placed_at__isnull=False)

    def awaiting_payment(self) -> Self:
        """Orders that hold stock while the customer pays."""
        return self.filter(status=Order.OrderStatus.PENDING, placed_at__isnull=True)

    def sold(self) -> Self:
        """Placed orders that count towards sales."""
        return self.placed().exclude(status=Order.OrderStatus.CANCELLED)


class Order(TimestampedModel):
    """A purchase, created with fixed prices before the customer pays.

    `placed_at` is set once, when payment succeeds. Everything about the buyer, the
    address and the prices is copied here, so later edits elsewhere change nothing.
    """

    class OrderStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        CONFIRMED = "confirmed", "Confirmed"
        SHIPPED = "shipped", "Shipped"
        DELIVERED = "delivered", "Delivered"
        CANCELLED = "cancelled", "Cancelled"

    user = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="orders",
        help_text="User who placed this order",
    )
    cart = models.ForeignKey(
        "Cart",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="orders",
        help_text="Cart this order was made from",
    )
    order_number = models.CharField(
        max_length=50, unique=True, help_text="Unique order number"
    )
    status = models.CharField(
        max_length=20,
        choices=OrderStatus.choices,
        default=OrderStatus.PENDING,
        help_text="Current status of the order",
    )
    placed_at = models.DateTimeField(
        null=True, blank=True, help_text="When payment succeeded"
    )
    reserved_until = models.DateTimeField(
        null=True, blank=True, help_text="Stock is held for payment until this time"
    )
    fingerprint = models.CharField(
        max_length=64,
        blank=True,
        help_text="Hash of the contents, used to recognise a repeated checkout",
    )

    currency = models.CharField(max_length=3, default="usd")
    subtotal = models.DecimalField(
        max_digits=10, decimal_places=2, help_text="Subtotal of all items"
    )
    shipping_cost = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text="Shipping cost",
    )
    coupon_discount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text="Discount amount from applied coupon",
    )
    total = models.DecimalField(
        max_digits=10, decimal_places=2, help_text="Total amount including shipping"
    )

    buyer_first_name = models.CharField(max_length=150, blank=True)
    buyer_last_name = models.CharField(max_length=150, blank=True)
    buyer_email = models.CharField(max_length=254, blank=True)
    buyer_phone = models.CharField(max_length=20, blank=True)
    ship_address = models.CharField(max_length=255, blank=True)
    ship_city = models.CharField(max_length=100, blank=True)
    ship_postal_code = models.CharField(max_length=20, blank=True)
    ship_country = models.CharField(max_length=100, blank=True)
    ship_country_code = models.CharField(max_length=2, blank=True)
    shipping_method_name = models.CharField(max_length=100, blank=True)
    courier_name = models.CharField(max_length=100, blank=True)
    coupon_code = models.CharField(max_length=20, blank=True)

    payment = models.OneToOneField(
        "Payment",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="order",
        help_text="Payment associated with this order. Empty for free orders",
    )
    shipping_address = models.ForeignKey(
        "profile.Address",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="orders",
        help_text="Address book entry the shipping details were copied from",
    )
    shipping_method = models.ForeignKey(
        "ShippingMethod",
        on_delete=models.PROTECT,
        related_name="orders",
        help_text="Shipping method used for this order",
    )
    applied_coupon = models.ForeignKey(
        "Coupon",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="orders",
        help_text="Applied coupon to this order",
    )
    notes = models.TextField(blank=True, help_text="Additional notes for the order")

    objects = OrderQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Order"
        verbose_name_plural = "Orders"
        indexes = [
            models.Index(fields=["user", "status"]),
            models.Index(fields=["status", "created_at"]),
            models.Index(fields=["placed_at"]),
            models.Index(fields=["status", "reserved_until"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["user"],
                condition=models.Q(status="pending", placed_at__isnull=True),
                name="unique_unpaid_order_per_user",
            )
        ]

    def __str__(self) -> str:
        return f"Order {self.order_number} ({self.status})"

    def save(self, *args: Any, **kwargs: Any) -> None:
        if not self.order_number:
            self.order_number = f"ORD-{uuid.uuid4().hex[:16].upper()}"
        super().save(*args, **kwargs)

    @property
    def buyer_name(self) -> str:
        return f"{self.buyer_first_name} {self.buyer_last_name}".strip()

    @property
    def full_address(self) -> str:
        parts = (
            self.ship_address,
            self.ship_city,
            self.ship_postal_code,
            self.ship_country,
        )
        return ", ".join(part for part in parts if part)
