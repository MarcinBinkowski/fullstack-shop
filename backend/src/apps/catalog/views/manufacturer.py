from django.db.models import Count, Q, QuerySet
from rest_framework import viewsets
from rest_framework.filters import SearchFilter
from rest_framework.permissions import BasePermission
from rest_framework.serializers import BaseSerializer

from apps.catalog.models import Manufacturer
from apps.catalog.serializers import (
    ManufacturerSerializer,
    ManufacturerSummarySerializer,
)
from apps.profile.permissions import ADMIN_ROLES, ReadOnlyOrRoles, is_staff_role
from shopdjango.filters import ShopFilterBackend, StableOrderingFilter


class ManufacturerViewSet(viewsets.ModelViewSet[Manufacturer]):
    queryset = Manufacturer.objects.annotate(
        active_product_count=Count("products", filter=Q(products__is_visible=True))
    )
    serializer_class = ManufacturerSerializer
    filter_backends = [ShopFilterBackend, SearchFilter, StableOrderingFilter]
    filterset_fields = ["id"]
    search_fields = ["name", "slug", "description", "website"]
    ordering_fields = [
        "id",
        "name",
        "slug",
        "description",
        "website",
        "is_active",
        "created_at",
        "updated_at",
    ]
    ordering = ["name"]
    pagination_class = None

    def get_permissions(self) -> list[BasePermission]:
        return [ReadOnlyOrRoles(ADMIN_ROLES)]

    def get_queryset(self) -> QuerySet[Manufacturer]:
        queryset = super().get_queryset()
        if is_staff_role(self.request.user):
            return queryset
        return queryset.filter(is_active=True)

    def get_serializer_class(self) -> type[BaseSerializer[Manufacturer]]:
        if self.action == "list":
            return ManufacturerSummarySerializer
        return ManufacturerSerializer
