from typing import Any, ClassVar

from rest_framework import serializers

from apps.checkout.models import Coupon, CouponRedemption


class CouponSerializer(serializers.ModelSerializer[Coupon]):
    """Coupon management, for staff."""

    usage_count = serializers.SerializerMethodField()

    class Meta:
        model = Coupon
        fields = [
            "id",
            "code",
            "name",
            "description",
            "discount_amount",
            "valid_from",
            "valid_until",
            "max_uses",
            "max_uses_per_user",
            "usage_count",
        ]
        read_only_fields = ["id"]
        extra_kwargs: ClassVar[dict[str, Any]] = {
            "max_uses": {"min_value": 1},
            "max_uses_per_user": {"min_value": 1},
        }

    def get_usage_count(self, obj: Coupon) -> int:
        """Listings annotate the count. A single coupon is counted here."""
        annotated: int | None = getattr(obj, "usage_count", None)
        return obj.redemptions.count() if annotated is None else annotated

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        start = attrs.get("valid_from", getattr(self.instance, "valid_from", None))
        end = attrs.get("valid_until", getattr(self.instance, "valid_until", None))
        if start and end and start >= end:
            raise serializers.ValidationError(
                {"valid_until": "The coupon must end after it starts."}
            )
        return attrs


class AppliedCouponSerializer(serializers.ModelSerializer[Coupon]):
    """What a customer may know about a coupon."""

    class Meta:
        model = Coupon
        fields = ["id", "code", "name", "description", "discount_amount", "valid_until"]
        read_only_fields = fields


class CouponRedemptionSerializer(serializers.ModelSerializer[CouponRedemption]):
    coupon = AppliedCouponSerializer(read_only=True)
    order_number = serializers.CharField(source="order.order_number", read_only=True)

    class Meta:
        model = CouponRedemption
        fields = [
            "id",
            "coupon",
            "order_number",
            "discount_amount",
            "original_total",
            "final_total",
            "created_at",
        ]
        read_only_fields = fields


class CouponValidationRequestSerializer(serializers.Serializer[Any]):
    code = serializers.CharField(max_length=20, help_text="Coupon code to apply")


class CouponValidationResponseSerializer(serializers.Serializer[Any]):
    coupon = AppliedCouponSerializer()
    applied_discount = serializers.DecimalField(max_digits=10, decimal_places=2)
    cart_total = serializers.DecimalField(max_digits=None, decimal_places=2)


class CouponRemoveResponseSerializer(serializers.Serializer[Any]):
    message = serializers.CharField()
