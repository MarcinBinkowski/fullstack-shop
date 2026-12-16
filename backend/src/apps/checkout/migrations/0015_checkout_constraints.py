from django.contrib.postgres.operations import AddConstraintNotValid
from django.db import migrations, models


class Migration(migrations.Migration):
    """Coupons and shipping prices that break the new rules are left for an admin.

    Their constraints are added without checking old rows, and apply to every change.
    """

    dependencies = [("checkout", "0014_backfill_orders")]

    operations = [
        migrations.DeleteModel(
            name="CartStatus",
        ),
        migrations.RemoveField(
            model_name="cart",
            name="coupon_discount",
        ),
        migrations.RemoveField(
            model_name="cartitem",
            name="unit_price",
        ),
        migrations.AlterField(
            model_name="payment",
            name="stripe_payment_intent_id",
            field=models.CharField(blank=True, max_length=255, null=True, unique=True),
        ),
        migrations.AddConstraint(
            model_name="cart",
            constraint=models.UniqueConstraint(
                condition=models.Q(("status", "active")),
                fields=("user",),
                name="unique_active_cart_per_user",
            ),
        ),
        migrations.AddConstraint(
            model_name="cartitem",
            constraint=models.CheckConstraint(
                condition=models.Q(("quantity__gt", 0)),
                name="cart_item_quantity_positive",
            ),
        ),
        AddConstraintNotValid(
            model_name="coupon",
            constraint=models.CheckConstraint(
                condition=models.Q(("discount_amount__gt", 0)),
                name="coupon_discount_positive",
            ),
        ),
        AddConstraintNotValid(
            model_name="coupon",
            constraint=models.CheckConstraint(
                condition=models.Q(("valid_from__lt", models.F("valid_until"))),
                name="coupon_dates_ordered",
            ),
        ),
        migrations.AddConstraint(
            model_name="order",
            constraint=models.UniqueConstraint(
                condition=models.Q(("placed_at__isnull", True), ("status", "pending")),
                fields=("user",),
                name="unique_unpaid_order_per_user",
            ),
        ),
        migrations.AddConstraint(
            model_name="shipment",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ("delivered_at__isnull", True),
                    models.Q(
                        ("shipped_at__isnull", False),
                        ("shipped_at__lte", models.F("delivered_at")),
                    ),
                    _connector="OR",
                ),
                name="shipment_delivered_after_shipped",
            ),
        ),
        AddConstraintNotValid(
            model_name="shippingmethod",
            constraint=models.CheckConstraint(
                condition=models.Q(("price__gte", 0)),
                name="shipping_price_not_negative",
            ),
        ),
    ]
