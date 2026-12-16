from django.db.models import Count, QuerySet
from drf_spectacular.utils import extend_schema
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.filters import SearchFilter
from rest_framework.permissions import BasePermission, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response

from apps.checkout.models import Coupon, CouponRedemption
from apps.checkout.serializers.coupon import (
    CouponRedemptionSerializer,
    CouponRemoveResponseSerializer,
    CouponSerializer,
    CouponValidationRequestSerializer,
    CouponValidationResponseSerializer,
)
from apps.checkout.services.coupons import apply_coupon, remove_coupon
from apps.profile.permissions import (
    ADMIN_ROLES,
    STAFF_ROLES,
    RolesAllowed,
    is_staff_role,
    signed_in_user,
)
from shopdjango.filters import ShopFilterBackend, StableOrderingFilter


class CouponViewSet(viewsets.ModelViewSet[Coupon]):
    """Staff see coupons and admins manage them. Customers apply them by code."""

    throttle_scope: str | None = None
    queryset = Coupon.objects.annotate(usage_count=Count("redemptions"))
    serializer_class = CouponSerializer
    filter_backends = [ShopFilterBackend, SearchFilter, StableOrderingFilter]
    filterset_fields = ["id"]
    search_fields = ["code", "name", "description"]
    ordering_fields = [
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
        "created_at",
        "updated_at",
    ]
    ordering = ["code"]

    def get_permissions(self) -> list[BasePermission]:
        if self.action in {"validate", "remove"}:
            return [IsAuthenticated()]
        return [RolesAllowed(write=ADMIN_ROLES, read=STAFF_ROLES)]

    @extend_schema(
        summary="Apply a coupon to the cart",
        request=CouponValidationRequestSerializer,
        responses={200: CouponValidationResponseSerializer},
    )
    @action(detail=False, methods=["post"], throttle_scope="coupon")
    def validate(self, request: Request) -> Response:
        user = signed_in_user(request)
        serializer = CouponValidationRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        cart = apply_coupon(user, serializer.validated_data["code"])
        return Response(
            CouponValidationResponseSerializer(
                {
                    "coupon": cart.applied_coupon,
                    "applied_discount": cart.coupon_discount,
                    "cart_total": cart.total,
                }
            ).data
        )

    @extend_schema(
        summary="Remove the coupon from the cart",
        request=None,
        responses={200: CouponRemoveResponseSerializer},
    )
    @action(detail=False, methods=["post"])
    def remove(self, request: Request) -> Response:
        user = signed_in_user(request)
        remove_coupon(user)
        return Response({"message": "Coupon removed successfully"})


class CouponRedemptionViewSet(viewsets.ReadOnlyModelViewSet[CouponRedemption]):
    """Coupon uses in placed orders. Customers see their own."""

    permission_classes = [IsAuthenticated]
    queryset = CouponRedemption.objects.select_related("coupon", "order").filter(
        order__placed_at__isnull=False
    )
    serializer_class = CouponRedemptionSerializer
    filter_backends = [ShopFilterBackend, SearchFilter, StableOrderingFilter]
    filterset_fields = ["id"]
    search_fields = ["coupon__code", "coupon__name", "order__order_number"]
    ordering_fields = [
        "id",
        "created_at",
        "discount_amount",
        "original_total",
        "final_total",
        "coupon__code",
        "coupon__name",
        "order__order_number",
    ]
    ordering = ["-created_at"]

    def get_queryset(self) -> QuerySet[CouponRedemption]:
        queryset = super().get_queryset()
        if is_staff_role(self.request.user):
            return queryset
        return queryset.filter(user_id=signed_in_user(self.request).pk)
