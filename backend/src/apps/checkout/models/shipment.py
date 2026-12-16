from django.db import models

from apps.common.models import TimestampedModel


class Shipment(TimestampedModel):
    """Shipment tracking for orders."""

    order = models.OneToOneField(
        "Order",
        on_delete=models.CASCADE,
        related_name="shipment",
        help_text="Order this shipment is for",
    )
    shipped_at = models.DateTimeField(
        null=True, blank=True, help_text="When the package was shipped"
    )
    delivered_at = models.DateTimeField(
        null=True, blank=True, help_text="When the package was delivered"
    )
    shipping_address = models.TextField(
        help_text="Shipping address at time of shipment"
    )

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Shipment"
        verbose_name_plural = "Shipments"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(delivered_at__isnull=True)
                | models.Q(
                    shipped_at__isnull=False, shipped_at__lte=models.F("delivered_at")
                ),
                name="shipment_delivered_after_shipped",
            )
        ]

    def __str__(self) -> str:
        return f"Shipment for Order {self.order.order_number}"
