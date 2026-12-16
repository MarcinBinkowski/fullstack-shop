from django.db.models import QuerySet
from drf_spectacular.utils import extend_schema
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.filters import SearchFilter
from rest_framework.permissions import BasePermission
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.serializers import BaseSerializer

from apps.catalog.models import ProductImage
from apps.catalog.serializers import (
    ProductImageSerializer,
    ProductImageUpdateSerializer,
)
from apps.profile.permissions import ADMIN_ROLES, ReadOnlyOrRoles, is_staff_role
from shopdjango.filters import ShopFilterBackend, StableOrderingFilter


class ProductImageViewSet(viewsets.ModelViewSet[ProductImage]):
    queryset = ProductImage.objects.select_related("product")
    serializer_class = ProductImageSerializer
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]
    filter_backends = [ShopFilterBackend, SearchFilter, StableOrderingFilter]
    filterset_fields = ["id", "product"]
    search_fields = ["product__name", "product__sku"]
    ordering_fields = [
        "id",
        "sort_order",
        "is_primary",
        "created_at",
        "updated_at",
        "product__name",
        "product__sku",
    ]
    ordering = ["sort_order", "created_at"]

    def get_permissions(self) -> list[BasePermission]:
        return [ReadOnlyOrRoles(ADMIN_ROLES)]

    def get_queryset(self) -> QuerySet[ProductImage]:
        queryset = super().get_queryset()
        if is_staff_role(self.request.user):
            return queryset
        return queryset.filter(product__is_visible=True)

    def get_serializer_class(self) -> type[BaseSerializer[ProductImage]]:
        if self.action == "partial_update":
            return ProductImageUpdateSerializer
        return ProductImageSerializer

    @extend_schema(
        request={"multipart/form-data": ProductImageSerializer},
        responses={201: ProductImageSerializer},
    )
    def create(self, request: Request, *args: object, **kwargs: object) -> Response:
        """Upload a product image."""
        return super().create(request, *args, **kwargs)

    @extend_schema(request=None, responses=ProductImageSerializer)
    @action(detail=True, methods=["post"])
    def set_primary(self, request: Request, pk: str | None = None) -> Response:
        """Make this the primary image of its product."""
        image = self.get_object()
        image.is_primary = True
        image.save()
        return Response(self.get_serializer(image).data)
