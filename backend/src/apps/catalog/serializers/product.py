from typing import Any

from django.db import transaction
from rest_framework import serializers

from apps.catalog.models import Category, Manufacturer, Product, Tag
from apps.catalog.serializers.category import CategorySummarySerializer
from apps.catalog.serializers.manufacturer import ManufacturerSummarySerializer
from apps.catalog.serializers.product_image import ProductImageSerializer
from apps.catalog.serializers.tag import TagSerializer
from apps.catalog.services.alerts import announce_back_in_stock, announce_sale
from apps.catalog.services.inventory import MAX_STOCK
from shopdjango.utils import presign_download

CARD_FIELDS = [
    "id",
    "name",
    "slug",
    "short_description",
    "price",
    "original_price",
    "current_price",
    "discount_percentage",
    "sku",
    "stock_quantity",
    "is_visible",
    "is_on_sale",
    "is_in_stock",
    "is_available",
    "category",
    "manufacturer",
    "primary_image",
    "created_at",
]


class ProductListSerializer(serializers.ModelSerializer[Product]):
    """A product card. Load products with `Product.objects.for_listing()`."""

    category = CategorySummarySerializer(read_only=True)
    manufacturer = ManufacturerSummarySerializer(read_only=True, allow_null=True)
    primary_image = serializers.SerializerMethodField()
    current_price = serializers.DecimalField(
        max_digits=10, decimal_places=2, read_only=True
    )

    class Meta:
        model = Product
        fields = CARD_FIELDS
        read_only_fields = fields

    def get_primary_image(self, obj: Product) -> str | None:
        image = obj.primary_image
        return presign_download(image.image.name) if image else None


class ProductDetailSerializer(ProductListSerializer):
    tags = TagSerializer(many=True, read_only=True)
    images = ProductImageSerializer(many=True, read_only=True)

    class Meta:
        model = Product
        fields = [
            *CARD_FIELDS,
            "description",
            "tags",
            "images",
            "sale_start",
            "sale_end",
            "updated_at",
        ]
        read_only_fields = fields


class ProductWriteSerializer(serializers.ModelSerializer[Product]):
    """Creates and updates products. Answers with the full product."""

    category_id = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.all(), source="category"
    )
    manufacturer_id = serializers.PrimaryKeyRelatedField(
        queryset=Manufacturer.objects.all(),
        source="manufacturer",
        required=False,
        allow_null=True,
    )
    tag_ids = serializers.PrimaryKeyRelatedField(
        queryset=Tag.objects.all(), source="tags", many=True, required=False
    )

    class Meta:
        model = Product
        fields = [
            "name",
            "slug",
            "description",
            "short_description",
            "price",
            "original_price",
            "sku",
            "stock_quantity",
            "category_id",
            "manufacturer_id",
            "tag_ids",
            "is_visible",
            "sale_start",
            "sale_end",
        ]
        extra_kwargs = {"stock_quantity": {"max_value": MAX_STOCK}}

    def _require_active(
        self, value: Category | Manufacturer | None, current_id: int | None, label: str
    ) -> None:
        """Inactive records cannot be newly chosen, but may stay selected."""
        if value is not None and not value.is_active and value.pk != current_id:
            raise serializers.ValidationError(f"This {label} is not active.")

    def validate_category_id(self, value: Category) -> Category:
        current = self.instance.category_id if self.instance else None
        self._require_active(value, current, "category")
        return value

    def validate_manufacturer_id(
        self, value: Manufacturer | None
    ) -> Manufacturer | None:
        current = self.instance.manufacturer_id if self.instance else None
        self._require_active(value, current, "manufacturer")
        return value

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        """Check the product as it will be stored, not only the fields sent."""

        def final(name: str) -> Any:
            return attrs.get(name, getattr(self.instance, name, None))

        start, end = final("sale_start"), final("sale_end")
        if start and end and start >= end:
            raise serializers.ValidationError(
                {"sale_end": "Sale start date must be before sale end date."}
            )
        if final("price") > final("original_price"):
            raise serializers.ValidationError(
                {"price": "The sale price cannot be higher than the regular price."}
            )
        return attrs

    def create(self, validated_data: dict[str, Any]) -> Product:
        with transaction.atomic():
            return super().create(validated_data)

    def update(self, instance: Product, validated_data: dict[str, Any]) -> Product:
        """Write only the fields that were sent.

        The row is locked and stock is left alone unless given, so an edit cannot
        undo a sale that happened while the form was open.
        """
        tags = validated_data.pop("tags", None)
        with transaction.atomic():
            product = Product.objects.select_for_update().get(pk=instance.pk)
            was_empty = product.stock_quantity == 0
            price_before = product.current_price
            for name, value in validated_data.items():
                setattr(product, name, value)
            product.save(update_fields=[*validated_data, "updated_at"])
            if tags is not None:
                product.tags.set(tags)
            if product.is_visible:
                if was_empty and product.stock_quantity > 0:
                    announce_back_in_stock(product)
                if product.is_on_sale and product.current_price < price_before:
                    announce_sale(product)
        return product

    def to_representation(self, instance: Product) -> dict[str, Any]:
        data: dict[str, Any] = ProductDetailSerializer(
            instance, context=self.context
        ).data
        return data
