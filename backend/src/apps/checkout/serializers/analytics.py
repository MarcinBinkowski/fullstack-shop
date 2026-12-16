from typing import Any

from rest_framework import serializers

from apps.checkout.serializers.order import OrderSerializer
from apps.checkout.services.analytics import PERIODS


class PeriodSerializer(serializers.Serializer[Any]):
    period = serializers.ChoiceField(choices=list(PERIODS), default="7d")


class ShippingMethodEntrySerializer(serializers.Serializer[Any]):
    name = serializers.CharField()
    count = serializers.IntegerField()


class ShippingMethodsSerializer(serializers.Serializer[Any]):
    entries = ShippingMethodEntrySerializer(many=True)
    total = serializers.IntegerField()


class ProductEntrySerializer(serializers.Serializer[Any]):
    name = serializers.CharField()
    qty = serializers.IntegerField()
    revenue = serializers.DecimalField(max_digits=16, decimal_places=2)


class ProductsSerializer(serializers.Serializer[Any]):
    entries = ProductEntrySerializer(many=True)
    totalQty = serializers.IntegerField()


class QuantityEntrySerializer(serializers.Serializer[Any]):
    name = serializers.CharField()
    qty = serializers.IntegerField()


class CouponUsageSerializer(serializers.Serializer[Any]):
    used = serializers.IntegerField()
    total = serializers.IntegerField()


class DashboardStatsSerializer(serializers.Serializer[Any]):
    period = serializers.CharField()
    orders_count = serializers.IntegerField()
    revenue = serializers.DecimalField(max_digits=16, decimal_places=2)
    avg_order = serializers.DecimalField(max_digits=16, decimal_places=2)
    items_sold = serializers.IntegerField()
    shipping_methods = ShippingMethodsSerializer()
    products = ProductsSerializer()
    manufacturers = QuantityEntrySerializer(many=True)
    tags = QuantityEntrySerializer(many=True)
    coupon_usage = CouponUsageSerializer()
    recent_orders = OrderSerializer(many=True)
