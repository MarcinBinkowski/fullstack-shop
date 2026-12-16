from rest_framework import viewsets
from rest_framework.filters import SearchFilter
from rest_framework.permissions import BasePermission

from apps.catalog.models import Supplier
from apps.catalog.serializers import SupplierSerializer
from apps.profile.permissions import ADMIN_ROLES, STAFF_ROLES, RolesAllowed
from shopdjango.filters import ShopFilterBackend, StableOrderingFilter


class SupplierViewSet(viewsets.ModelViewSet[Supplier]):
    queryset = Supplier.objects.all()
    serializer_class = SupplierSerializer
    filter_backends = [ShopFilterBackend, SearchFilter, StableOrderingFilter]
    filterset_fields = ["id"]
    search_fields = ["name", "contact_email", "phone"]
    ordering_fields = [
        "id",
        "name",
        "contact_email",
        "phone",
        "created_at",
        "updated_at",
    ]
    ordering = ["name"]

    def get_permissions(self) -> list[BasePermission]:
        return [RolesAllowed(write=ADMIN_ROLES, read=STAFF_ROLES)]
