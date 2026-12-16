from django.db.models import QuerySet
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import status, viewsets
from rest_framework.filters import SearchFilter
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.checkout.models import Order, Payment, ShippingMethod
from apps.checkout.serializers.payment import (
    CheckoutSessionResponseSerializer,
    ConfirmPaymentSerializer,
    CreateCheckoutSessionSerializer,
    PaymentConfirmationResponseSerializer,
    PaymentSerializer,
)
from apps.checkout.services.checkout import start_checkout
from apps.checkout.services.payments import REFUNDING, sync_payment, sync_refund
from apps.checkout.services.stripe_gateway import (
    InvalidWebhook,
    PaymentProviderError,
    get_gateway,
)
from apps.profile.models import Address
from apps.profile.permissions import is_staff_role, signed_in_user
from shopdjango.exceptions import BusinessError
from shopdjango.filters import ShopFilterBackend, StableOrderingFilter


class PaymentViewSet(viewsets.ReadOnlyModelViewSet[Payment]):
    """Payments. Customers see their own, staff see all."""

    permission_classes = [IsAuthenticated]
    queryset = Payment.objects.all()
    serializer_class = PaymentSerializer
    filter_backends = [ShopFilterBackend, SearchFilter, StableOrderingFilter]
    filterset_fields = ["id", "status"]
    search_fields = [
        "stripe_payment_intent_id",
        "description",
        "status",
        "user__email",
    ]
    ordering_fields = [
        "id",
        "status",
        "amount",
        "description",
        "created_at",
        "updated_at",
        "stripe_payment_intent_id",
        "user__email",
    ]
    ordering = ["-created_at"]

    def get_queryset(self) -> QuerySet[Payment]:
        queryset = super().get_queryset()
        if is_staff_role(self.request.user):
            return queryset
        return queryset.filter(user_id=signed_in_user(self.request).pk)


class CreateCheckoutSessionView(APIView):
    throttle_scope = "checkout"

    @extend_schema(
        request=CreateCheckoutSessionSerializer,
        responses={200: CheckoutSessionResponseSerializer},
        tags=["checkout"],
    )
    def post(self, request: Request) -> Response:
        """Reserve the cart's products and prepare a Stripe payment for them."""
        user = signed_in_user(request)
        serializer = CreateCheckoutSessionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        address = get_object_or_404(
            Address, pk=data["shipping_address_id"], profile__user=user
        )
        method = get_object_or_404(ShippingMethod, pk=data["shipping_method_id"])
        result = start_checkout(user, address, method, data.get("expected_total"))
        order = result.order
        payment = order.payment
        return Response(
            CheckoutSessionResponseSerializer(
                {
                    "order_number": order.order_number,
                    "requires_payment": payment is not None,
                    "client_secret": result.client_secret,
                    "payment_intent_id": (
                        payment.stripe_payment_intent_id if payment else None
                    ),
                    "payment_id": payment.pk if payment else None,
                    "amount": order.total,
                    "currency": order.currency,
                    "reserved_until": order.reserved_until,
                }
            ).data
        )


class ConfirmPaymentIntentView(APIView):
    throttle_scope = "checkout"

    @extend_schema(
        request=ConfirmPaymentSerializer,
        responses={
            200: PaymentConfirmationResponseSerializer,
            202: PaymentConfirmationResponseSerializer,
        },
        tags=["checkout"],
    )
    def post(self, request: Request) -> Response:
        """Check a payment with Stripe and place its order. Safe to repeat."""
        serializer = ConfirmPaymentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        payment = get_object_or_404(
            Payment,
            stripe_payment_intent_id=serializer.validated_data["session_id"],
            user_id=signed_in_user(request).pk,
        )
        if payment.status == Payment.PaymentStatus.COMPLETED:
            placed = Order.objects.filter(payment=payment).first()
            if placed is None:
                raise BusinessError(
                    "This payment has no order. Please contact the shop.",
                    code="order_missing",
                    status_code=409,
                )
            return self._respond(placed, payment, success=True)
        try:
            order = sync_payment(serializer.validated_data["session_id"])
        except PaymentProviderError as exc:
            raise BusinessError(
                "The payment could not be checked. Please try again.",
                code="payment_unavailable",
                status_code=503,
            ) from exc
        payment.refresh_from_db()

        statuses = Payment.PaymentStatus
        if order is not None and payment.status == statuses.COMPLETED:
            return self._respond(order, payment, success=True)
        if order is not None and payment.status == statuses.PROCESSING:
            return self._respond(order, payment, success=False)
        if payment.status in REFUNDING:
            raise BusinessError(
                "The order could not be completed, so the payment is being refunded.",
                code="payment_refunded",
                status_code=409,
            )
        raise BusinessError(
            "The payment is not completed.", code="payment_incomplete", status_code=409
        )

    def _respond(self, order: Order, payment: Payment, *, success: bool) -> Response:
        message = (
            "Payment confirmed and order created successfully"
            if success
            else "Your payment is being processed"
        )
        return Response(
            PaymentConfirmationResponseSerializer(
                {
                    "success": success,
                    "payment_id": payment.pk,
                    "order_number": order.order_number,
                    "message": message,
                    "amount_paid": payment.amount,
                    "currency": order.currency,
                }
            ).data,
            status=status.HTTP_200_OK if success else status.HTTP_202_ACCEPTED,
        )


class StripeWebhookView(APIView):
    """Receives payment events. The signature is what proves they are genuine."""

    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = []

    @extend_schema(exclude=True)
    def post(self, request: Request) -> Response:
        signature = request.headers.get("Stripe-Signature", "")
        try:
            event = get_gateway().parse_webhook(request.body, signature)
        except InvalidWebhook:
            return Response(status=status.HTTP_400_BAD_REQUEST)
        if event.intent_id is None:
            return Response(status=status.HTTP_200_OK)
        try:
            if event.type.startswith("payment_intent."):
                sync_payment(event.intent_id)
            elif event.type.startswith("refund."):
                sync_refund(event.intent_id)
        except PaymentProviderError:
            return Response(status=status.HTTP_503_SERVICE_UNAVAILABLE)
        return Response(status=status.HTTP_200_OK)
