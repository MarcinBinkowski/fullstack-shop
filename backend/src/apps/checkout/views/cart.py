from django.contrib.auth.models import User
from django.db.models import Prefetch, QuerySet
from drf_spectacular.utils import extend_schema
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.serializers import BaseSerializer

from apps.catalog.models import Product
from apps.checkout.models import Cart
from apps.checkout.serializers.cart import CartListSerializer, CartSerializer
from apps.profile.permissions import signed_in_user
from shopdjango.filters import ShopFilterBackend, StableOrderingFilter


def carts_of(user: User) -> QuerySet[Cart]:
    """A user's carts with everything needed to show them."""
    return (
        Cart.objects.filter(user=user)
        .select_related(
            "shipping_method",
            "applied_coupon",
            "shipping_address__country",
            "shipping_address__profile__user",
        )
        .prefetch_related(
            Prefetch("items__product", queryset=Product.objects.for_listing())
        )
    )


class CartViewSet(viewsets.ReadOnlyModelViewSet[Cart]):
    """A customer's own carts. They change only through items, coupons and checkout."""

    permission_classes = [IsAuthenticated]
    queryset = Cart.objects.none()
    serializer_class = CartSerializer
    filter_backends = [ShopFilterBackend, StableOrderingFilter]
    filterset_fields = ["id", "status"]
    ordering_fields = ["status", "created_at", "updated_at"]
    ordering = ["-created_at"]

    def get_queryset(self) -> QuerySet[Cart]:
        return carts_of(signed_in_user(self.request))

    def get_serializer_class(self) -> type[BaseSerializer[Cart]]:
        return CartListSerializer if self.action == "list" else CartSerializer

    @extend_schema(responses=CartSerializer)
    @action(detail=False, methods=["get"])
    def current(self, request: Request) -> Response:
        """Get the active cart, creating it when there is none."""
        user = signed_in_user(request)
        active = Cart.get_or_create_active_cart(user)
        cart = carts_of(user).get(pk=active.pk)
        return Response(self.get_serializer(cart).data)
