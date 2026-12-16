from typing import Any

from rest_framework import serializers

from apps.checkout.models import Order, OrderProcessingNote


class OrderProcessingNoteSerializer(serializers.ModelSerializer[OrderProcessingNote]):
    order = serializers.PrimaryKeyRelatedField(queryset=Order.objects.placed())
    order_number = serializers.CharField(source="order.order_number", read_only=True)
    staff_member_name = serializers.CharField(
        source="staff_member.email", read_only=True
    )

    class Meta:
        model = OrderProcessingNote
        fields = [
            "id",
            "order",
            "order_number",
            "staff_member",
            "staff_member_name",
            "note",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "staff_member", "created_at", "updated_at"]

    def create(self, validated_data: dict[str, Any]) -> OrderProcessingNote:
        validated_data["staff_member"] = self.context["request"].user
        return super().create(validated_data)
