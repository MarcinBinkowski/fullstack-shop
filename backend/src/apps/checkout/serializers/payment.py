from typing import Any

from rest_framework import serializers

from apps.checkout.models import Payment


class PaymentSerializer(serializers.ModelSerializer[Payment]):
    class Meta:
        model = Payment
        fields = [
            "id",
            "amount",
            "status",
            "stripe_payment_intent_id",
            "description",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class CreateCheckoutSessionSerializer(serializers.Serializer[Any]):
    shipping_address_id = serializers.IntegerField(
        help_text="One of the customer's own addresses"
    )
    shipping_method_id = serializers.IntegerField()
    expected_total = serializers.DecimalField(
        max_digits=20,
        decimal_places=2,
        required=False,
        help_text="Total shown to the customer. Checkout stops if it has changed",
    )


class CheckoutSessionResponseSerializer(serializers.Serializer[Any]):
    order_number = serializers.CharField()
    requires_payment = serializers.BooleanField(
        help_text="False when a coupon covers everything and the order is complete"
    )
    client_secret = serializers.CharField(allow_null=True)
    payment_intent_id = serializers.CharField(allow_null=True)
    payment_id = serializers.IntegerField(allow_null=True)
    amount = serializers.DecimalField(max_digits=10, decimal_places=2)
    currency = serializers.CharField()
    reserved_until = serializers.DateTimeField(allow_null=True)


class ConfirmPaymentSerializer(serializers.Serializer[Any]):
    session_id = serializers.CharField(
        max_length=255, help_text="Stripe payment intent id"
    )


class PaymentConfirmationResponseSerializer(serializers.Serializer[Any]):
    success = serializers.BooleanField(
        help_text="False while the bank is still processing the payment"
    )
    payment_id = serializers.IntegerField()
    order_number = serializers.CharField()
    message = serializers.CharField()
    amount_paid = serializers.DecimalField(max_digits=10, decimal_places=2)
    currency = serializers.CharField()
