from typing import Any

from rest_framework import serializers

from apps.catalog.models import Product, WishlistItem
from apps.catalog.serializers.product import ProductListSerializer


class WishlistItemSerializer(serializers.ModelSerializer[WishlistItem]):
    product = ProductListSerializer(read_only=True)

    class Meta:
        model = WishlistItem
        fields = ["id", "product", "created_at"]
        read_only_fields = fields


class WishlistItemCreateSerializer(serializers.Serializer[WishlistItem]):
    """Adds a product. Adding it again returns the existing item."""

    product_id = serializers.PrimaryKeyRelatedField(
        queryset=Product.objects.visible(), source="product"
    )

    def create(self, validated_data: dict[str, Any]) -> WishlistItem:
        item, _ = WishlistItem.objects.get_or_create(
            user=self.context["request"].user, product=validated_data["product"]
        )
        return item

    def to_representation(self, instance: WishlistItem) -> dict[str, Any]:
        data: dict[str, Any] = WishlistItemSerializer(
            instance, context=self.context
        ).data
        return data


class WishlistCheckSerializer(serializers.Serializer[Any]):
    product_id = serializers.IntegerField()
    is_in_wishlist = serializers.BooleanField()
    wishlist_item_id = serializers.IntegerField(allow_null=True)
