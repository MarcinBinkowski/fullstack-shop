from rest_framework import viewsets
from rest_framework.filters import SearchFilter
from rest_framework.permissions import BasePermission

from apps.catalog.models import ProductDelivery
from apps.catalog.serializers import ProductDeliverySerializer
from apps.catalog.services.deliveries import delete_delivery
from apps.profile.permissions import ADMIN_ROLES, STAFF_ROLES, RolesAllowed
from shopdjango.filters import ShopFilterBackend, StableOrderingFilter


class ProductDeliveryViewSet(viewsets.ModelViewSet[ProductDelivery]):
    queryset = ProductDelivery.objects.select_related("supplier", "product")
    serializer_class = ProductDeliverySerializer
    filter_backends = [ShopFilterBackend, SearchFilter, StableOrderingFilter]
    filterset_fields = ["id", "product", "supplier"]
    search_fields = [
        "supplier__name",
        "supplier__contact_email",
        "supplier__phone",
        "product__name",
        "product__sku",
    ]
    ordering_fields = [
        "id",
        "delivery_date",
        "quantity",
        "cost_per_unit",
        "created_at",
        "updated_at",
        "supplier__name",
        "product__name",
        "product__sku",
    ]
    ordering = ["-delivery_date"]

    def get_permissions(self) -> list[BasePermission]:
        return [RolesAllowed(write=ADMIN_ROLES, read=STAFF_ROLES)]

    def perform_destroy(self, instance: ProductDelivery) -> None:
        delete_delivery(instance.pk)
