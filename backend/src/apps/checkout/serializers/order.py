from typing import Any

from rest_framework import serializers

from apps.catalog.models import Product
from apps.checkout.models import Order, OrderItem
from shopdjango.utils import presign_download


class OrderedProductSerializer(serializers.ModelSerializer[Product]):
    """Links a line to the live product. Name and SKU on the line are the originals."""

    primary_image = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = ["id", "name", "slug", "sku", "is_visible", "primary_image"]
        read_only_fields = fields

    def get_primary_image(self, obj: Product) -> str | None:
        image = obj.primary_image
        return presign_download(image.image.name) if image else None


class OrderItemSerializer(serializers.ModelSerializer[OrderItem]):
    product = OrderedProductSerializer(read_only=True, allow_null=True)

    class Meta:
        model = OrderItem
        fields = [
            "id",
            "product",
            "product_name",
            "product_sku",
            "quantity",
            "unit_price",
            "total_price",
        ]
        read_only_fields = fields


class OrderSerializer(serializers.ModelSerializer[Order]):
    buyer_name = serializers.CharField(read_only=True)

    class Meta:
        model = Order
        fields = [
            "id",
            "order_number",
            "status",
            "currency",
            "subtotal",
            "shipping_cost",
            "coupon_discount",
            "total",
            "buyer_name",
            "buyer_email",
            "placed_at",
            "created_at",
        ]
        read_only_fields = fields


class OrderAddressSerializer(serializers.Serializer[Order]):
    """The delivery address as it was when the order was made."""

    address = serializers.CharField(source="ship_address")
    city = serializers.CharField(source="ship_city")
    postal_code = serializers.CharField(source="ship_postal_code")
    country = serializers.CharField(source="ship_country")
    country_code = serializers.CharField(source="ship_country_code")
    full_address = serializers.CharField()


class OrderShippingMethodSerializer(serializers.Serializer[Order]):
    id = serializers.IntegerField(source="shipping_method_id")
    name = serializers.CharField(source="shipping_method_name")
    courier_name = serializers.CharField()
    price = serializers.DecimalField(
        source="shipping_cost", max_digits=10, decimal_places=2
    )


class OrderCouponSerializer(serializers.Serializer[Order]):
    code = serializers.CharField(source="coupon_code")
    discount_amount = serializers.DecimalField(
        source="coupon_discount", max_digits=10, decimal_places=2
    )


class OrderDetailSerializer(OrderSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    shipping_address = OrderAddressSerializer(source="*", read_only=True)
    shipping_method = OrderShippingMethodSerializer(source="*", read_only=True)
    applied_coupon = OrderCouponSerializer(source="*", read_only=True, allow_null=True)

    class Meta:
        model = Order
        fields = [
            *OrderSerializer.Meta.fields,
            "buyer_phone",
            "notes",
            "shipping_address",
            "shipping_method",
            "applied_coupon",
            "items",
        ]
        read_only_fields = fields

    def to_representation(self, instance: Order) -> dict[str, Any]:
        data = super().to_representation(instance)
        if not instance.coupon_code:
            data["applied_coupon"] = None
        return data
