import django_filters
from django.db.models import QuerySet
from rest_framework import viewsets
from rest_framework.filters import SearchFilter
from rest_framework.permissions import SAFE_METHODS, IsAuthenticated
from rest_framework.serializers import BaseSerializer

from apps.profile.models import Address
from apps.profile.permissions import (
    ADMIN_ROLES,
    STAFF_ROLES,
    get_user_role,
    signed_in_user,
)
from apps.profile.serializers import (
    AddressCreateSerializer,
    AddressListSerializer,
    AddressSerializer,
    AddressUpdateSerializer,
)
from shopdjango.filters import ShopFilterBackend, ShopFilterSet, StableOrderingFilter


class AddressFilter(ShopFilterSet):
    mine = django_filters.BooleanFilter(
        method="filter_mine", help_text="Only the current user's addresses"
    )

    class Meta:
        model = Address
        fields = ["id", "profile"]

    def filter_mine(
        self, queryset: QuerySet[Address], name: str, value: bool
    ) -> QuerySet[Address]:
        return queryset.filter(profile__user=self.request.user) if value else queryset


class AddressViewSet(viewsets.ModelViewSet[Address]):
    """Customers manage their own addresses. Staff read all, admins edit all."""

    permission_classes = [IsAuthenticated]
    queryset = Address.objects.select_related("profile__user", "country")
    serializer_class = AddressSerializer
    filter_backends = [ShopFilterBackend, SearchFilter, StableOrderingFilter]
    filterset_class = AddressFilter
    search_fields = [
        "label",
        "address",
        "city",
        "postal_code",
        "country__name",
        "country__code",
        "profile__first_name",
        "profile__last_name",
        "profile__user__email",
    ]
    ordering_fields = [
        "id",
        "label",
        "address",
        "city",
        "postal_code",
        "is_default",
        "created_at",
        "updated_at",
        "country__name",
        "profile__user__email",
    ]
    ordering = ["-is_default", "label", "id"]

    def get_queryset(self) -> QuerySet[Address]:
        queryset = super().get_queryset()
        role = get_user_role(self.request.user)
        allowed = STAFF_ROLES if self.request.method in SAFE_METHODS else ADMIN_ROLES
        if role in allowed:
            return queryset
        return queryset.filter(profile__user_id=signed_in_user(self.request).pk)

    def get_serializer_class(self) -> type[BaseSerializer[Address]]:
        return {
            "list": AddressListSerializer,
            "create": AddressCreateSerializer,
            "update": AddressUpdateSerializer,
            "partial_update": AddressUpdateSerializer,
        }.get(self.action, AddressSerializer)
