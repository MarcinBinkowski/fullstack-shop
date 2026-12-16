from django.db.models import Prefetch, QuerySet
from drf_spectacular.utils import extend_schema
from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.filters import SearchFilter
from rest_framework.permissions import BasePermission, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response

from apps.catalog.models import (
    NotificationHistory,
    NotificationPreference,
    Product,
)
from apps.catalog.serializers import (
    NotificationHistorySerializer,
    NotificationPreferenceSerializer,
)
from apps.profile.permissions import IsStaffRole, is_staff_role, signed_in_user
from shopdjango.filters import ShopFilterBackend, StableOrderingFilter


@extend_schema(tags=["notifications"])
class NotificationPreferenceViewSet(
    mixins.ListModelMixin, viewsets.GenericViewSet[NotificationPreference]
):
    """Staff see everyone's preferences. People manage their own through `me`."""

    queryset = NotificationPreference.objects.select_related("user")
    serializer_class = NotificationPreferenceSerializer
    filter_backends = [ShopFilterBackend, SearchFilter, StableOrderingFilter]
    filterset_fields = ["id"]
    search_fields = ["user__email"]
    ordering_fields = [
        "id",
        "stock_alerts_enabled",
        "price_drop_alerts_enabled",
        "created_at",
        "updated_at",
        "user__email",
    ]
    ordering = ["-created_at"]

    def get_permissions(self) -> list[BasePermission]:
        return [IsAuthenticated()] if self.action == "me" else [IsStaffRole()]

    @extend_schema(
        methods=["GET"],
        responses=NotificationPreferenceSerializer,
    )
    @extend_schema(
        methods=["PATCH"],
        request=NotificationPreferenceSerializer(partial=True),
        responses=NotificationPreferenceSerializer,
    )
    @action(detail=False, methods=["get", "patch"])
    def me(self, request: Request) -> Response:
        """Read or update the current user's notification preferences."""
        preference, _ = NotificationPreference.objects.get_or_create(
            user=signed_in_user(request)
        )
        if request.method == "PATCH":
            serializer = self.get_serializer(
                preference, data=request.data, partial=True
            )
            serializer.is_valid(raise_exception=True)
            preference = serializer.save()
        return Response(self.get_serializer(preference).data)


@extend_schema(tags=["notifications"])
class NotificationHistoryViewSet(viewsets.ReadOnlyModelViewSet[NotificationHistory]):
    """Sent notifications. People see their own, staff see all."""

    permission_classes = [IsAuthenticated]
    queryset = NotificationHistory.objects.all()
    serializer_class = NotificationHistorySerializer
    filter_backends = [ShopFilterBackend, SearchFilter, StableOrderingFilter]
    filterset_fields = ["id", "user", "notification_type", "status"]
    search_fields = [
        "product__name",
        "product__sku",
        "title",
        "body",
        "user__email",
    ]
    ordering_fields = [
        "id",
        "created_at",
        "updated_at",
        "notification_type",
        "status",
        "title",
        "product__name",
        "product__sku",
        "user__email",
    ]
    ordering = ["-created_at"]

    def get_queryset(self) -> QuerySet[NotificationHistory]:
        queryset = NotificationHistory.objects.prefetch_related(
            Prefetch("product", Product.objects.prefetch_related("images"))
        )
        if is_staff_role(self.request.user):
            return queryset
        return queryset.filter(user_id=signed_in_user(self.request).pk)
