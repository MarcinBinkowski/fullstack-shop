from django.db.models import Prefetch, QuerySet
from drf_spectacular.utils import extend_schema
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.filters import SearchFilter
from rest_framework.permissions import BasePermission, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.serializers import BaseSerializer

from apps.catalog.models import Product
from apps.checkout.filters import OrderFilter
from apps.checkout.models import Order, OrderProcessingNote
from apps.checkout.serializers.order import OrderDetailSerializer, OrderSerializer
from apps.checkout.serializers.order_processing_note import (
    OrderProcessingNoteSerializer,
)
from apps.checkout.services.orders import cancel_placed_order
from apps.profile.permissions import (
    ADMIN_ROLES,
    IsStaffRole,
    RolesAllowed,
    is_staff_role,
    signed_in_user,
)
from shopdjango.filters import ShopFilterBackend, StableOrderingFilter


class OrderViewSet(viewsets.ReadOnlyModelViewSet[Order]):
    """Placed orders. Customers see their own, staff see all.

    Orders are only created by checkout, and their status follows the shipment.
    """

    queryset = Order.objects.placed()
    serializer_class = OrderSerializer
    filter_backends = [ShopFilterBackend, SearchFilter, StableOrderingFilter]
    filterset_class = OrderFilter
    search_fields = [
        "order_number",
        "status",
        "buyer_email",
        "buyer_first_name",
        "buyer_last_name",
        "shipping_method_name",
        "courier_name",
        "coupon_code",
    ]
    ordering_fields = [
        "id",
        "order_number",
        "status",
        "subtotal",
        "shipping_cost",
        "coupon_discount",
        "total",
        "placed_at",
        "created_at",
        "updated_at",
        "buyer_email",
        "shipping_method_name",
        "coupon_code",
    ]
    ordering = ["-placed_at"]

    def get_permissions(self) -> list[BasePermission]:
        if self.action == "cancel":
            return [RolesAllowed(write=ADMIN_ROLES)]
        return [IsAuthenticated()]

    def get_queryset(self) -> QuerySet[Order]:
        queryset = super().get_queryset()
        if self.action != "list":
            queryset = queryset.prefetch_related(
                Prefetch(
                    "items__product",
                    queryset=Product.objects.prefetch_related("images"),
                )
            )
        if is_staff_role(self.request.user):
            return queryset
        return queryset.filter(user_id=signed_in_user(self.request).pk)

    def get_serializer_class(self) -> type[BaseSerializer[Order]]:
        return OrderSerializer if self.action == "list" else OrderDetailSerializer

    @extend_schema(
        summary="Cancel and refund an order",
        request=None,
        responses={200: OrderDetailSerializer},
    )
    @action(detail=True, methods=["post"])
    def cancel(self, request: Request, pk: str | None = None) -> Response:
        """Cancel a confirmed order before it ships. Returns stock and the payment."""
        cancel_placed_order(self.get_object().pk, signed_in_user(request).pk)
        return Response(self.get_serializer(self.get_object()).data)


class OrderProcessingNoteViewSet(viewsets.ModelViewSet[OrderProcessingNote]):
    """Internal notes about orders, for staff only."""

    queryset = OrderProcessingNote.objects.select_related("order", "staff_member")
    serializer_class = OrderProcessingNoteSerializer
    permission_classes = [IsStaffRole]
    filter_backends = [ShopFilterBackend, SearchFilter, StableOrderingFilter]
    filterset_fields = ["id", "order"]
    search_fields = ["order__order_number", "note", "staff_member__email"]
    ordering_fields = [
        "id",
        "note",
        "created_at",
        "updated_at",
        "order__order_number",
        "order__status",
        "staff_member__email",
    ]
    ordering = ["-created_at"]
