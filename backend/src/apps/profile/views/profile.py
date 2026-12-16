from typing import Any

from django.db.models import QuerySet
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.filters import SearchFilter
from rest_framework.permissions import SAFE_METHODS, BasePermission, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.serializers import BaseSerializer

from apps.profile.models import Profile
from apps.profile.permissions import (
    ADMIN_ROLES,
    STAFF_ROLES,
    RolesAllowed,
    get_user_role,
    signed_in_user,
)
from apps.profile.serializers import (
    CheckoutStatusSerializer,
    ProfileAdminUpdateSerializer,
    ProfileListSerializer,
    ProfileSelfUpdateSerializer,
    ProfileSerializer,
)
from shopdjango.exceptions import BusinessError
from shopdjango.filters import ShopFilterBackend, StableOrderingFilter


@extend_schema_view(
    update=extend_schema(
        description="Admins change any profile. Customers change only their own, also under `me`.",
        request=ProfileAdminUpdateSerializer,
    ),
    partial_update=extend_schema(
        description="Admins change any profile. Customers change only their own, also under `me`.",
        request=ProfileAdminUpdateSerializer,
    ),
)
class ProfileViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet[Profile],
):
    """Profiles are created together with the user account, never through the API."""

    queryset = Profile.objects.select_related("user").prefetch_related("addresses")
    serializer_class = ProfileSerializer
    filter_backends = [ShopFilterBackend, SearchFilter, StableOrderingFilter]
    filterset_fields = ["id", "role"]
    search_fields = ["first_name", "last_name", "phone_number", "user__email"]
    ordering_fields = [
        "id",
        "first_name",
        "last_name",
        "phone_number",
        "date_of_birth",
        "role",
        "profile_completed",
        "created_at",
        "updated_at",
        "user__email",
    ]
    ordering = ["-created_at"]

    def get_permissions(self) -> list[BasePermission]:
        if self.action == "destroy":
            return [RolesAllowed(ADMIN_ROLES)]
        return [IsAuthenticated()]

    def get_queryset(self) -> QuerySet[Profile]:
        queryset = super().get_queryset()
        role = get_user_role(self.request.user)
        allowed = STAFF_ROLES if self.request.method in SAFE_METHODS else ADMIN_ROLES
        if role in allowed:
            return queryset
        return queryset.filter(user_id=signed_in_user(self.request).pk)

    def get_serializer_class(self) -> type[BaseSerializer[Profile]]:
        if self.action == "list":
            return ProfileListSerializer
        if self.action in {"update", "partial_update"}:
            if get_user_role(self.request.user) in ADMIN_ROLES:
                return ProfileAdminUpdateSerializer
            return ProfileSelfUpdateSerializer
        return ProfileSerializer

    @extend_schema(methods=["GET"], responses=ProfileSerializer)
    @extend_schema(
        methods=["PATCH"],
        request=ProfileSelfUpdateSerializer,
        responses=ProfileSerializer,
    )
    @action(detail=False, methods=["get", "patch"])
    def me(self, request: Request) -> Response:
        """Read or update the current user's own profile."""
        profile = signed_in_user(request).profile
        if request.method == "PATCH":
            serializer = ProfileSelfUpdateSerializer(
                profile, data=request.data, partial=True
            )
            serializer.is_valid(raise_exception=True)
            profile = serializer.save()
        return Response(ProfileSerializer(profile).data)

    @extend_schema(responses=CheckoutStatusSerializer)
    @action(detail=False, methods=["get"], pagination_class=None, filter_backends=[])
    def checkout_status(self, request: Request) -> Response:
        """Tell whether the current user's profile is complete enough to order."""
        missing = signed_in_user(request).profile.get_missing_checkout_fields()
        return Response({"is_checkout_ready": not missing, "missing_fields": missing})

    def destroy(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        """Delete the whole account. Accounts with orders are kept."""
        profile = self.get_object()
        if profile.user_id == signed_in_user(request).pk:
            raise BusinessError(
                "You cannot delete your own account.", code="own_account"
            )
        profile.user.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
