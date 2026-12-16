from rest_framework import serializers

from apps.catalog.models import Category


class CategorySerializer(serializers.ModelSerializer[Category]):
    active_product_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Category
        fields = [
            "id",
            "name",
            "slug",
            "description",
            "is_active",
            "active_product_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class CategorySummarySerializer(serializers.ModelSerializer[Category]):
    """Category as shown inside a product."""

    class Meta:
        model = Category
        fields = ["id", "name", "slug"]
