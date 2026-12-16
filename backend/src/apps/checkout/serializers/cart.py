from typing import Any

from rest_framework import serializers

from apps.catalog.models import Product
from apps.catalog.serializers.product import ProductListSerializer
from apps.checkout.models import Cart, CartItem
from apps.checkout.serializers.coupon import AppliedCouponSerializer
from apps.checkout.serializers.shipping_method import ShippingMethodSerializer
from apps.checkout.services.carts import MAX_QUANTITY
from apps.profile.serializers.address import AddressSerializer


class MoneyField(serializers.DecimalField):
    def __init__(self, **kwargs: Any) -> None:
        super().__init__(max_digits=None, decimal_places=2, read_only=True, **kwargs)


class CartItemSerializer(serializers.ModelSerializer[CartItem]):
    product = ProductListSerializer(read_only=True)
    unit_price = MoneyField()
    total_price = MoneyField()

    class Meta:
        model = CartItem
        fields = [
            "id",
            "product",
            "quantity",
            "unit_price",
            "total_price",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class CartItemCreateSerializer(serializers.Serializer[CartItem]):
    product_id = serializers.PrimaryKeyRelatedField(
        queryset=Product.objects.filter(is_visible=True), source="product"
    )
    quantity = serializers.IntegerField(default=1, min_value=1, max_value=MAX_QUANTITY)


class CartItemQuantitySerializer(serializers.Serializer[CartItem]):
    amount = serializers.IntegerField(
        default=1,
        min_value=1,
        max_value=MAX_QUANTITY,
        help_text="Amount to increase/decrease quantity by",
    )


class CartItemUpdateQuantitySerializer(serializers.Serializer[CartItem]):
    quantity = serializers.IntegerField(
        min_value=1,
        max_value=MAX_QUANTITY,
        help_text="New quantity for the cart item",
    )


class CartListSerializer(serializers.ModelSerializer[Cart]):
    item_count = serializers.IntegerField(read_only=True)
    subtotal = MoneyField()
    shipping_cost = MoneyField()

    class Meta:
        model = Cart
        fields = [
            "id",
            "status",
            "item_count",
            "subtotal",
            "shipping_cost",
            "created_at",
        ]
        read_only_fields = fields


class CartSerializer(serializers.ModelSerializer[Cart]):
    items = CartItemSerializer(many=True, read_only=True)
    shipping_address = AddressSerializer(read_only=True, allow_null=True)
    shipping_method = ShippingMethodSerializer(read_only=True, allow_null=True)
    applied_coupon = AppliedCouponSerializer(read_only=True, allow_null=True)
    item_count = serializers.IntegerField(read_only=True)
    subtotal = MoneyField()
    shipping_cost = MoneyField()
    coupon_discount = MoneyField()
    total = MoneyField()

    class Meta:
        model = Cart
        fields = [
            "id",
            "user",
            "status",
            "items",
            "shipping_address",
            "shipping_method",
            "applied_coupon",
            "item_count",
            "subtotal",
            "shipping_cost",
            "coupon_discount",
            "total",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields
