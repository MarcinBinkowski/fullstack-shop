from datetime import datetime
from typing import Any, ClassVar

from django.db import transaction
from rest_framework import serializers

from apps.checkout.models import Order, Shipment
from apps.checkout.services.orders import lock_order
from apps.common.validators import validate_not_in_future


def _whole_minute(moment: datetime) -> datetime:
    return moment.replace(second=0, microsecond=0)


class ShipmentSerializer(serializers.ModelSerializer[Shipment]):
    """A shipment. A database trigger derives the order status from its dates."""

    shipping_method = serializers.CharField(
        source="order.shipping_method_name", read_only=True
    )
    courier = serializers.CharField(source="order.courier_name", read_only=True)
    order_number = serializers.CharField(source="order.order_number", read_only=True)
    order_status = serializers.ChoiceField(
        source="order.status", choices=Order.OrderStatus.choices, read_only=True
    )
    order_user_email = serializers.CharField(source="order.buyer_email", read_only=True)

    class Meta:
        model = Shipment
        fields = [
            "id",
            "order",
            "order_number",
            "order_status",
            "order_user_email",
            "shipping_method",
            "courier",
            "shipped_at",
            "delivered_at",
            "shipping_address",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "order", "created_at", "updated_at"]
        extra_kwargs: ClassVar[dict[str, Any]] = {
            "shipped_at": {"validators": [validate_not_in_future]},
            "delivered_at": {"validators": [validate_not_in_future]},
        }

    def _check_dates(self, shipment: Shipment) -> None:
        shipped, delivered = shipment.shipped_at, shipment.delivered_at
        if delivered and not shipped:
            raise serializers.ValidationError(
                {"delivered_at": "Set the shipping date first."}
            )
        if delivered and shipped and delivered < shipped:
            raise serializers.ValidationError(
                {"delivered_at": "Delivery cannot be earlier than shipping."}
            )

    def update(self, instance: Shipment, validated_data: dict[str, Any]) -> Shipment:
        """Write only the fields that were sent, on top of the current row."""
        with transaction.atomic():
            order, _ = lock_order(instance.order_id)
            if order.status == Order.OrderStatus.CANCELLED:
                raise serializers.ValidationError("This order was cancelled.")
            shipment = Shipment.objects.select_related("order").get(pk=instance.pk)
            for name, value in validated_data.items():
                setattr(shipment, name, value)
            self._check_dates(shipment)
            shipped = validated_data.get("shipped_at")
            # The form has no seconds, so compare whole minutes.
            if shipped and order.placed_at and shipped < _whole_minute(order.placed_at):
                raise serializers.ValidationError(
                    {"shipped_at": "Shipping cannot be earlier than the order."}
                )
            shipment.save(update_fields=[*validated_data, "updated_at"])
        shipment.order.refresh_from_db(fields=["status"])
        return shipment
