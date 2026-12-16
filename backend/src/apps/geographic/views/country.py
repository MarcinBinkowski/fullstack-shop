from rest_framework import viewsets
from rest_framework.filters import SearchFilter
from rest_framework.permissions import BasePermission

from apps.geographic.models import Country
from apps.geographic.serializers import CountrySerializer
from apps.profile.permissions import ADMIN_ROLES, ReadOnlyOrRoles
from shopdjango.filters import ShopFilterBackend, StableOrderingFilter


class CountryViewSet(viewsets.ModelViewSet[Country]):
    queryset = Country.objects.all()
    serializer_class = CountrySerializer
    filter_backends = [ShopFilterBackend, SearchFilter, StableOrderingFilter]
    filterset_fields = ["id"]
    search_fields = ["code", "name"]
    ordering_fields = ["id", "code", "name", "created_at", "updated_at"]
    ordering = ["name"]
    pagination_class = None

    def get_permissions(self) -> list[BasePermission]:
        return [ReadOnlyOrRoles(ADMIN_ROLES)]
