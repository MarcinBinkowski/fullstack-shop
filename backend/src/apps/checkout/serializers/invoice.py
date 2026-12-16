from typing import Any, ClassVar

from django.db import transaction
from rest_framework import serializers

from apps.checkout.models import Invoice, InvoiceTemplate
from apps.checkout.services.invoice_templates import (
    MAX_TEMPLATE_LENGTH,
    InvalidTemplate,
    validate_template,
)


class InvoiceTemplateSerializer(serializers.ModelSerializer[InvoiceTemplate]):
    content = serializers.CharField(max_length=MAX_TEMPLATE_LENGTH)
    created_by_name = serializers.CharField(
        source="created_by.username", read_only=True, default=None
    )

    class Meta:
        model = InvoiceTemplate
        fields = [
            "id",
            "name",
            "content",
            "is_default",
            "created_by",
            "created_by_name",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["created_by", "created_at", "updated_at"]
        # Saving a new default demotes the old one, so two are not an error.
        extra_kwargs: ClassVar[dict[str, Any]] = {"is_default": {"validators": []}}

    def validate_content(self, value: str) -> str:
        try:
            validate_template(value)
        except InvalidTemplate as exc:
            raise serializers.ValidationError(f"Invalid template: {exc}") from exc
        return value

    def _clear_default(self, validated_data: dict[str, Any]) -> None:
        if validated_data.get("is_default"):
            current = InvoiceTemplate.objects.select_for_update().filter(
                is_default=True
            )
            InvoiceTemplate.objects.filter(
                pk__in=[template.pk for template in current]
            ).update(is_default=False)

    def create(self, validated_data: dict[str, Any]) -> InvoiceTemplate:
        validated_data["created_by"] = self.context["request"].user
        with transaction.atomic():
            self._clear_default(validated_data)
            return super().create(validated_data)

    def update(
        self, instance: InvoiceTemplate, validated_data: dict[str, Any]
    ) -> InvoiceTemplate:
        with transaction.atomic():
            self._clear_default(validated_data)
            return super().update(instance, validated_data)


class InvoiceSerializer(serializers.ModelSerializer[Invoice]):
    order_number = serializers.CharField(source="order.order_number", read_only=True)

    class Meta:
        model = Invoice
        fields = [
            "id",
            "order",
            "order_number",
            "invoice_number",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class TemplateVariablesResponseSerializer(serializers.Serializer[Any]):
    variables = serializers.DictField(
        child=serializers.ListField(child=serializers.CharField())
    )
