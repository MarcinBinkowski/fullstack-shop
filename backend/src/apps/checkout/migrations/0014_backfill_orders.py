from django.db import migrations

MERGE_ACTIVE_CARTS = """
CREATE TEMPORARY TABLE kept_cart ON COMMIT DROP AS
SELECT DISTINCT ON (user_id) user_id, id
FROM checkout_cart
WHERE status = 'active' AND user_id IS NOT NULL
ORDER BY user_id, updated_at DESC, id DESC;

INSERT INTO checkout_cartitem
    (cart_id, product_id, quantity, unit_price, created_at, updated_at)
SELECT kept.id, item.product_id, MAX(item.quantity), MAX(item.unit_price), now(), now()
FROM checkout_cartitem AS item
JOIN checkout_cart AS cart ON cart.id = item.cart_id AND cart.status = 'active'
JOIN kept_cart AS kept ON kept.user_id = cart.user_id AND kept.id <> cart.id
GROUP BY kept.id, item.product_id
ON CONFLICT (cart_id, product_id) DO NOTHING;

UPDATE checkout_cart AS cart SET status = 'abandoned', updated_at = now()
FROM kept_cart AS kept
WHERE cart.user_id = kept.user_id AND cart.status = 'active' AND cart.id <> kept.id;

DELETE FROM checkout_cartitem WHERE quantity = 0;
"""

# Orders used to be created after payment. A pending one without a completed payment
# was never paid, so it is cancelled rather than sent to fulfilment.
SNAPSHOT_ORDERS = """
UPDATE checkout_order AS o SET
    placed_at = o.created_at,
    buyer_first_name = COALESCE(profile.first_name, ''),
    buyer_last_name = COALESCE(profile.last_name, ''),
    buyer_phone = COALESCE(profile.phone_number, ''),
    buyer_email = buyer.email
FROM auth_user AS buyer
LEFT JOIN profile_profile AS profile ON profile.user_id = buyer.id
WHERE buyer.id = o.user_id;

UPDATE checkout_order AS o SET status = 'cancelled', placed_at = NULL
WHERE o.status = 'pending' AND NOT EXISTS (
    SELECT 1 FROM checkout_payment AS payment
    WHERE payment.id = o.payment_id AND payment.status = 'completed'
);

UPDATE checkout_order SET status = 'confirmed' WHERE status = 'pending';

UPDATE checkout_order AS o SET
    ship_address = address.address,
    ship_city = address.city,
    ship_postal_code = address.postal_code,
    ship_country = country.name,
    ship_country_code = country.code
FROM profile_address AS address
JOIN geographic_country AS country ON country.id = address.country_id
WHERE address.id = o.shipping_address_id;

UPDATE checkout_order AS o SET
    shipping_method_name = method.name,
    courier_name = courier.name
FROM checkout_shippingmethod AS method
JOIN checkout_courier AS courier ON courier.id = method.courier_id
WHERE method.id = o.shipping_method_id;

UPDATE checkout_order AS o SET coupon_code = coupon.code
FROM checkout_coupon AS coupon
WHERE coupon.id = o.applied_coupon_id;

UPDATE checkout_orderitem AS item SET
    product_name = product.name,
    product_sku = product.sku
FROM catalog_product AS product
WHERE product.id = item.product_id;
"""

REPAIR_SHIPMENTS = """
UPDATE checkout_shipment SET shipped_at = delivered_at
WHERE delivered_at IS NOT NULL AND (shipped_at IS NULL OR shipped_at > delivered_at);

INSERT INTO checkout_shipment (order_id, shipping_address, created_at, updated_at)
SELECT o.id,
       concat_ws(', ', o.ship_address, o.ship_city, o.ship_postal_code, o.ship_country),
       now(), now()
FROM checkout_order AS o
WHERE o.placed_at IS NOT NULL
  AND NOT EXISTS (SELECT 1 FROM checkout_shipment AS s WHERE s.order_id = o.id);
"""

# An earlier migration filled invoices that had no stored HTML with the text "1".
# Without their row they are created again on the next download.
REMOVE_EMPTY_INVOICES = """
DELETE FROM checkout_invoice WHERE html_content IN ('', '1');

UPDATE checkout_payment SET stripe_payment_intent_id = NULL
WHERE stripe_payment_intent_id = '';
"""

# Keeps the Stripe id on the copy that has an order. Two orders for one payment need a
# person to decide, so in that case the unique constraint stops the upgrade.
UNLINK_DUPLICATE_PAYMENTS = """
UPDATE checkout_payment AS copy SET
    stripe_payment_intent_id = NULL,
    metadata = copy.metadata
        || jsonb_build_object('duplicate_of', copy.stripe_payment_intent_id)
FROM (
    SELECT payment.id, o.id AS order_id, ROW_NUMBER() OVER (
        PARTITION BY payment.stripe_payment_intent_id
        ORDER BY o.id IS NULL, payment.id
    ) AS position
    FROM checkout_payment AS payment
    LEFT JOIN checkout_order AS o ON o.payment_id = payment.id
    WHERE payment.stripe_payment_intent_id IS NOT NULL
) AS ranked
WHERE copy.id = ranked.id AND ranked.position > 1 AND ranked.order_id IS NULL;
"""


class Migration(migrations.Migration):
    """Copy buyer, address and product details into existing orders."""

    dependencies = [
        ("checkout", "0013_order_snapshots"),
        ("geographic", "0001_initial"),
    ]

    operations = [
        migrations.RunSQL(MERGE_ACTIVE_CARTS, migrations.RunSQL.noop),
        migrations.RunSQL(SNAPSHOT_ORDERS, migrations.RunSQL.noop),
        migrations.RunSQL(REPAIR_SHIPMENTS, migrations.RunSQL.noop),
        migrations.RunSQL(REMOVE_EMPTY_INVOICES, migrations.RunSQL.noop),
        migrations.RunSQL(UNLINK_DUPLICATE_PAYMENTS, migrations.RunSQL.noop),
    ]
