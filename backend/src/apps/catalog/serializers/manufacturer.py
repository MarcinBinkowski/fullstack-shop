from django.core.validators import URLValidator
from rest_framework import serializers

from apps.catalog.models import Manufacturer


class ManufacturerSerializer(serializers.ModelSerializer[Manufacturer]):
    active_product_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Manufacturer
        fields = [
            "id",
            "name",
            "slug",
            "description",
            "website",
            "is_active",
            "active_product_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "slug", "created_at", "updated_at"]
        extra_kwargs = {"name": {"min_length": 2}}

    def validate_website(self, value: str) -> str:
        """Accept a bare domain, and only ever store http(s) links."""
        if not value:
            return value
        if "://" not in value:
            value = f"https://{value}"
        limit = Manufacturer._meta.get_field("website").max_length
        if limit is not None and len(value) > limit:
            raise serializers.ValidationError(
                f"Ensure this field has no more than {limit} characters."
            )
        URLValidator(schemes=["http", "https"])(value)
        return value


class ManufacturerSummarySerializer(serializers.ModelSerializer[Manufacturer]):
    """Manufacturer as shown in lists and inside a product."""

    class Meta:
        model = Manufacturer
        fields = ["id", "name", "slug", "is_active", "created_at"]
