from django.db.models import Count, Q, QuerySet
from rest_framework import viewsets
from rest_framework.filters import SearchFilter
from rest_framework.permissions import BasePermission

from apps.catalog.models import Category
from apps.catalog.serializers import CategorySerializer
from apps.profile.permissions import ADMIN_ROLES, ReadOnlyOrRoles, is_staff_role
from shopdjango.filters import ShopFilterBackend, StableOrderingFilter


class CategoryViewSet(viewsets.ModelViewSet[Category]):
    queryset = Category.objects.annotate(
        active_product_count=Count("products", filter=Q(products__is_visible=True))
    )
    serializer_class = CategorySerializer
    filter_backends = [ShopFilterBackend, SearchFilter, StableOrderingFilter]
    filterset_fields = ["id"]
    search_fields = ["name", "slug", "description"]
    ordering_fields = [
        "id",
        "name",
        "slug",
        "description",
        "is_active",
        "created_at",
        "updated_at",
    ]
    ordering = ["name"]
    pagination_class = None

    def get_permissions(self) -> list[BasePermission]:
        return [ReadOnlyOrRoles(ADMIN_ROLES)]

    def get_queryset(self) -> QuerySet[Category]:
        queryset = super().get_queryset()
        if is_staff_role(self.request.user):
            return queryset
        return queryset.filter(is_active=True)
