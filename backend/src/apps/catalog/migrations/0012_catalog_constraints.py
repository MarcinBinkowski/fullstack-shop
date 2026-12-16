from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("catalog", "0011_repair_catalog_data")]

    operations = [
        migrations.AddConstraint(
            model_name="notificationhistory",
            constraint=models.UniqueConstraint(
                fields=("user", "event_key"), name="unique_notification_per_event"
            ),
        ),
        migrations.AddConstraint(
            model_name="product",
            constraint=models.CheckConstraint(
                condition=models.Q(("price__gt", 0), ("original_price__gt", 0)),
                name="product_prices_positive",
            ),
        ),
        migrations.AddConstraint(
            model_name="product",
            constraint=models.CheckConstraint(
                condition=models.Q(("price__lte", models.F("original_price"))),
                name="product_sale_price_not_above_original",
            ),
        ),
        migrations.AddConstraint(
            model_name="product",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ("sale_start__isnull", True),
                    ("sale_end__isnull", True),
                    ("sale_start__lt", models.F("sale_end")),
                    _connector="OR",
                ),
                name="product_sale_dates_ordered",
            ),
        ),
    ]
