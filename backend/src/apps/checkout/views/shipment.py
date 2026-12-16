from django.db.models import QuerySet
from rest_framework import mixins, viewsets
from rest_framework.filters import SearchFilter
from rest_framework.permissions import BasePermission

from apps.checkout.models import Shipment
from apps.checkout.serializers.shipment import ShipmentSerializer
from apps.profile.permissions import (
    STAFF_ROLES,
    ReadOnlyOrRoles,
    is_staff_role,
    signed_in_user,
)
from shopdjango.filters import ShopFilterBackend, StableOrderingFilter


class ShipmentViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet[Shipment],
):
    """Shipments are created with their order. Staff update them."""

    queryset = Shipment.objects.select_related("order")
    serializer_class = ShipmentSerializer
    filter_backends = [ShopFilterBackend, SearchFilter, StableOrderingFilter]
    filterset_fields = ["id", "order"]
    search_fields = [
        "order__order_number",
        "order__status",
        "order__buyer_email",
        "order__shipping_method_name",
        "order__courier_name",
        "shipping_address",
    ]
    ordering_fields = [
        "id",
        "shipped_at",
        "delivered_at",
        "created_at",
        "updated_at",
        "shipping_address",
        "order__order_number",
        "order__status",
        "order__buyer_email",
        "order__shipping_method__name",
        "order__shipping_method__courier__name",
    ]
    ordering = ["-created_at"]

    def get_permissions(self) -> list[BasePermission]:
        return [ReadOnlyOrRoles(STAFF_ROLES)]

    def get_queryset(self) -> QuerySet[Shipment]:
        queryset = super().get_queryset()
        if is_staff_role(self.request.user):
            return queryset
        return queryset.filter(order__user_id=signed_in_user(self.request).pk)
