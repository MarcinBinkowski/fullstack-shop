from django.db import migrations

# Orders that are unpaid or cancelled are never changed by their shipment.
DERIVE_STATUS = """
CREATE OR REPLACE FUNCTION update_order_status_on_shipment()
RETURNS TRIGGER AS $$
DECLARE
    new_status text := CASE
        WHEN NEW.delivered_at IS NOT NULL THEN 'delivered'
        WHEN NEW.shipped_at IS NOT NULL THEN 'shipped'
        ELSE 'confirmed'
    END;
BEGIN
    UPDATE checkout_order
    SET status = new_status, updated_at = now()
    WHERE id = NEW.order_id
      AND status IN ('confirmed', 'shipped', 'delivered')
      AND status <> new_status;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;
"""


class Migration(migrations.Migration):
    """Derive the order status from both shipment dates, including corrections."""

    dependencies = [("checkout", "0015_checkout_constraints")]

    operations = [migrations.RunSQL(DERIVE_STATUS, migrations.RunSQL.noop)]
