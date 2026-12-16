from django.db.models import Prefetch, QuerySet
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.filters import SearchFilter
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response

from apps.catalog.models import Product
from apps.checkout.models import Cart, CartItem
from apps.checkout.serializers.cart import (
    CartItemCreateSerializer,
    CartItemQuantitySerializer,
    CartItemSerializer,
    CartItemUpdateQuantitySerializer,
)
from apps.checkout.services.carts import add_item, change_quantity
from apps.profile.permissions import signed_in_user
from shopdjango.filters import StableOrderingFilter

QUANTITY_RESPONSES = {
    200: CartItemSerializer,
    204: OpenApiResponse(description="Quantity reached zero, the item was removed"),
}


class CartItemViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet[CartItem],
):
    """Items in the customer's active cart."""

    permission_classes = [IsAuthenticated]
    queryset = CartItem.objects.none()
    serializer_class = CartItemSerializer
    filter_backends = [SearchFilter, StableOrderingFilter]
    search_fields = ["product__name", "product__sku"]
    ordering_fields = ["created_at", "updated_at", "quantity", "product__name"]
    ordering = ["created_at"]
    pagination_class = None

    def get_queryset(self) -> QuerySet[CartItem]:
        return CartItem.objects.filter(
            cart__user=signed_in_user(self.request), cart__status=Cart.CartStatus.ACTIVE
        ).prefetch_related(Prefetch("product", queryset=Product.objects.for_listing()))

    def _respond(self, item: CartItem | None, code: int = 200) -> Response:
        if item is None:
            return Response(status=status.HTTP_204_NO_CONTENT)
        fresh = self.get_queryset().get(pk=item.pk)
        return Response(self.get_serializer(fresh).data, status=code)

    @extend_schema(
        request=CartItemCreateSerializer, responses={201: CartItemSerializer}
    )
    def create(self, request: Request) -> Response:
        """Add a product. Adding it again increases the quantity."""
        user = signed_in_user(request)
        serializer = CartItemCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        item = add_item(user, **serializer.validated_data)
        return self._respond(item, status.HTTP_201_CREATED)

    @extend_schema(request=CartItemQuantitySerializer, responses=CartItemSerializer)
    @action(detail=True, methods=["post"])
    def increase_quantity(self, request: Request, pk: str | None = None) -> Response:
        serializer = CartItemQuantitySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        amount = serializer.validated_data["amount"]
        return self._respond(change_quantity(self.get_object().pk, delta=amount))

    @extend_schema(request=CartItemQuantitySerializer, responses=QUANTITY_RESPONSES)
    @action(detail=True, methods=["post"])
    def decrease_quantity(self, request: Request, pk: str | None = None) -> Response:
        serializer = CartItemQuantitySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        amount = serializer.validated_data["amount"]
        return self._respond(change_quantity(self.get_object().pk, delta=-amount))

    @extend_schema(
        request=CartItemUpdateQuantitySerializer, responses=CartItemSerializer
    )
    @action(detail=True, methods=["post"])
    def update_quantity(self, request: Request, pk: str | None = None) -> Response:
        serializer = CartItemUpdateQuantitySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        quantity = serializer.validated_data["quantity"]
        return self._respond(change_quantity(self.get_object().pk, quantity=quantity))
