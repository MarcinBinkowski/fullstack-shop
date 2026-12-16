from django.db.models import Prefetch, QuerySet
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.filters import SearchFilter
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.serializers import BaseSerializer

from apps.catalog.models import Product, WishlistItem
from apps.catalog.serializers import (
    WishlistCheckSerializer,
    WishlistItemCreateSerializer,
    WishlistItemSerializer,
)
from apps.profile.permissions import signed_in_user
from shopdjango.filters import ShopFilterBackend, StableOrderingFilter


@extend_schema(tags=["wishlist"])
class WishlistViewSet(
    mixins.ListModelMixin,
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet[WishlistItem],
):
    """The current user's wishlist."""

    permission_classes = [IsAuthenticated]
    queryset = WishlistItem.objects.all()
    serializer_class = WishlistItemSerializer
    filter_backends = [ShopFilterBackend, SearchFilter, StableOrderingFilter]
    filterset_fields = ["id"]
    search_fields = [
        "product__name",
        "product__sku",
        "product__category__name",
        "product__manufacturer__name",
    ]
    ordering_fields = [
        "id",
        "created_at",
        "updated_at",
        "product__name",
        "product__sku",
        "product__price",
        "product__category__name",
        "product__manufacturer__name",
    ]
    ordering = ["-created_at"]
    pagination_class = None

    def get_queryset(self) -> QuerySet[WishlistItem]:
        return WishlistItem.objects.filter(
            user_id=signed_in_user(self.request).pk, product__is_visible=True
        ).prefetch_related(Prefetch("product", Product.objects.for_listing()))

    def get_serializer_class(self) -> type[BaseSerializer[WishlistItem]]:
        if self.action == "create":
            return WishlistItemCreateSerializer
        return WishlistItemSerializer

    @extend_schema(
        request=WishlistItemCreateSerializer,
        responses={201: WishlistItemSerializer},
    )
    def create(self, request: Request, *args: object, **kwargs: object) -> Response:
        """Add a product to the wishlist. Repeating the call is harmless."""
        return super().create(request, *args, **kwargs)

    @extend_schema(
        parameters=[OpenApiParameter("product_id", int, OpenApiParameter.PATH)],
        responses=WishlistCheckSerializer,
    )
    @action(
        detail=False,
        methods=["get"],
        url_path="check/(?P<product_id>[0-9]{1,18})",
        filter_backends=[],
    )
    def check_product(self, request: Request, product_id: str) -> Response:
        """Tell whether a product is in the current user's wishlist."""
        item_id = (
            WishlistItem.objects.filter(
                user_id=signed_in_user(request).pk, product_id=int(product_id)
            )
            .values_list("pk", flat=True)
            .first()
        )
        return Response(
            {
                "product_id": int(product_id),
                "is_in_wishlist": item_id is not None,
                "wishlist_item_id": item_id,
            }
        )
