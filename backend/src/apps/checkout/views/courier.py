from rest_framework import viewsets
from rest_framework.filters import SearchFilter
from rest_framework.permissions import BasePermission

from apps.checkout.models import Courier, ShippingMethod
from apps.checkout.serializers.courier import CourierSerializer
from apps.checkout.serializers.shipping_method import ShippingMethodSerializer
from apps.profile.permissions import ADMIN_ROLES, ReadOnlyOrRoles
from shopdjango.filters import ShopFilterBackend, StableOrderingFilter


class CourierViewSet(viewsets.ModelViewSet[Courier]):
    queryset = Courier.objects.all()
    serializer_class = CourierSerializer
    filter_backends = [ShopFilterBackend, SearchFilter, StableOrderingFilter]
    filterset_fields = ["id"]
    search_fields = ["name"]
    ordering_fields = ["id", "name", "created_at", "updated_at"]
    ordering = ["name"]

    def get_permissions(self) -> list[BasePermission]:
        return [ReadOnlyOrRoles(ADMIN_ROLES)]


class ShippingMethodViewSet(viewsets.ModelViewSet[ShippingMethod]):
    queryset = ShippingMethod.objects.select_related("courier")
    serializer_class = ShippingMethodSerializer
    filter_backends = [ShopFilterBackend, SearchFilter, StableOrderingFilter]
    filterset_fields = ["id"]
    search_fields = ["name", "courier__name"]
    ordering_fields = [
        "id",
        "name",
        "price",
        "created_at",
        "updated_at",
        "courier__name",
    ]
    ordering = ["name"]
    pagination_class = None

    def get_permissions(self) -> list[BasePermission]:
        return [ReadOnlyOrRoles(ADMIN_ROLES)]
