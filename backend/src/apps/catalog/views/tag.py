from rest_framework import viewsets
from rest_framework.filters import SearchFilter
from rest_framework.permissions import BasePermission

from apps.catalog.models import Tag
from apps.catalog.serializers import TagSerializer
from apps.profile.permissions import ADMIN_ROLES, ReadOnlyOrRoles
from shopdjango.filters import ShopFilterBackend, StableOrderingFilter


class TagViewSet(viewsets.ModelViewSet[Tag]):
    queryset = Tag.objects.all()
    serializer_class = TagSerializer
    filter_backends = [ShopFilterBackend, SearchFilter, StableOrderingFilter]
    filterset_fields = ["id"]
    search_fields = ["name", "slug"]
    ordering_fields = ["id", "name", "slug", "created_at", "updated_at"]
    ordering = ["name"]

    def get_permissions(self) -> list[BasePermission]:
        return [ReadOnlyOrRoles(ADMIN_ROLES)]
