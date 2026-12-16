from collections.abc import Mapping

from django.core.exceptions import ValidationError
from rest_framework import serializers

from apps.common.validators import validate_country_code
from apps.geographic.models import Country


class CountrySerializer(serializers.ModelSerializer[Country]):
    class Meta:
        model = Country
        fields = ["id", "code", "name", "created_at", "updated_at"]
        read_only_fields = ["id", "created_at", "updated_at"]
        extra_kwargs = {"code": {"min_length": 2}, "name": {"min_length": 2}}

    def to_internal_value(self, data: dict[str, object]) -> dict[str, object]:
        """Normalise the code first, so that uniqueness is checked in upper case."""
        if isinstance(data, Mapping) and isinstance(data.get("code"), str):
            data = {**dict(data.items()), "code": str(data["code"]).strip().upper()}
        result: dict[str, object] = super().to_internal_value(data)
        return result

    def validate(self, attrs: dict[str, object]) -> dict[str, object]:
        """An old record may hold a code that is no longer allowed."""
        if self.instance is not None and "code" not in attrs:
            try:
                validate_country_code(self.instance.code)
            except ValidationError as exc:
                raise serializers.ValidationError({"code": exc.messages}) from exc
        return attrs
