from typing import Any

from django.db.models import QuerySet
from drf_spectacular.utils import OpenApiResponse, extend_schema, extend_schema_view
from rest_framework import viewsets
from rest_framework.filters import SearchFilter
from rest_framework.permissions import BasePermission
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.serializers import BaseSerializer

from apps.catalog.filters import ProductFilter
from apps.catalog.models import Product
from apps.catalog.serializers import (
    ProductDetailSerializer,
    ProductListSerializer,
    ProductWriteSerializer,
)
from apps.profile.permissions import ADMIN_ROLES, ReadOnlyOrRoles, is_staff_role
from shopdjango.filters import ShopFilterBackend, StableOrderingFilter


@extend_schema_view(
    create=extend_schema(responses={201: ProductDetailSerializer}),
    update=extend_schema(responses=ProductDetailSerializer),
    partial_update=extend_schema(responses=ProductDetailSerializer),
)
class ProductViewSet(viewsets.ModelViewSet[Product]):
    queryset = Product.objects.all()
    serializer_class = ProductDetailSerializer
    filter_backends = [ShopFilterBackend, SearchFilter, StableOrderingFilter]
    filterset_class = ProductFilter
    search_fields = [
        "name",
        "slug",
        "description",
        "short_description",
        "sku",
        "category__name",
        "manufacturer__name",
        "tags__name",
    ]
    ordering_fields = [
        "id",
        "name",
        "slug",
        "price",
        "original_price",
        "effective_price",
        "sku",
        "stock_quantity",
        "is_visible",
        "created_at",
        "updated_at",
        "category__name",
        "manufacturer__name",
    ]
    ordering = ["-created_at"]

    def get_permissions(self) -> list[BasePermission]:
        return [ReadOnlyOrRoles(ADMIN_ROLES)]

    def get_queryset(self) -> QuerySet[Product]:
        queryset = Product.objects.for_listing().with_effective_price()
        if self.action != "list":
            queryset = queryset.prefetch_related("tags")
        if is_staff_role(self.request.user):
            return queryset
        return queryset.visible()

    def get_serializer_class(self) -> type[BaseSerializer[Product]]:
        if self.action == "list":
            return ProductListSerializer
        if self.action in {"create", "update", "partial_update"}:
            return ProductWriteSerializer
        return ProductDetailSerializer

    @extend_schema(
        responses={
            200: OpenApiResponse(description="Hidden, because orders refer to it"),
            204: OpenApiResponse(description="Deleted"),
        }
    )
    def destroy(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        """Delete a product, or hide it when past orders refer to it."""
        product = self.get_object()
        if product.order_items.exists():
            Product.objects.filter(pk=product.pk).update(is_visible=False)
            return Response(
                {"message": "The product has orders, so it was hidden instead."}
            )
        return super().destroy(request, *args, **kwargs)
