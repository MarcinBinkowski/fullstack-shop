from typing import Any, ClassVar

from rest_framework import serializers

from apps.catalog.models import ProductDelivery
from apps.catalog.services.deliveries import create_delivery, update_delivery
from apps.common.validators import validate_not_in_future


class ProductDeliverySerializer(serializers.ModelSerializer[ProductDelivery]):
    supplier_name = serializers.CharField(source="supplier.name", read_only=True)
    product_name = serializers.CharField(source="product.name", read_only=True)

    class Meta:
        model = ProductDelivery
        fields = [
            "id",
            "supplier",
            "supplier_name",
            "product",
            "product_name",
            "quantity",
            "delivery_date",
            "cost_per_unit",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]
        # Stock arrives as soon as a delivery is recorded.
        extra_kwargs: ClassVar[dict[str, Any]] = {
            "delivery_date": {"validators": [validate_not_in_future]}
        }

    def create(self, validated_data: dict[str, Any]) -> ProductDelivery:
        return create_delivery(**validated_data)

    def update(
        self, instance: ProductDelivery, validated_data: dict[str, Any]
    ) -> ProductDelivery:
        return update_delivery(instance.pk, **validated_data)
