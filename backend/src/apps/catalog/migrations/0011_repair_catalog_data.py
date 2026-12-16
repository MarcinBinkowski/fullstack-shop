from django.db import migrations

REPAIR_PRODUCTS = """
UPDATE catalog_product SET price = original_price
WHERE price <= 0 AND original_price > 0;

UPDATE catalog_product SET original_price = price
WHERE original_price <= 0 AND price > 0;

UPDATE catalog_product
SET price = 0.01, original_price = 0.01, is_visible = false
WHERE price <= 0 AND original_price <= 0;

UPDATE catalog_product SET price = original_price WHERE price > original_price;

UPDATE catalog_product SET sale_start = NULL, sale_end = NULL
WHERE sale_start >= sale_end;
"""

MARK_OLD_NOTIFICATIONS_SENT = """
UPDATE catalog_notificationhistory SET status = 'sent', sent_at = created_at;
"""


class Migration(migrations.Migration):
    """Repair rows that the constraints in the next migration would reject."""

    dependencies = [("catalog", "0010_catalog_hardening")]

    operations = [
        migrations.RunSQL(REPAIR_PRODUCTS, migrations.RunSQL.noop),
        migrations.RunSQL(MARK_OLD_NOTIFICATIONS_SENT, migrations.RunSQL.noop),
    ]
