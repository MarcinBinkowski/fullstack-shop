# Production hardening: design

Related: [requirements.md](requirements.md), [tasks.md](tasks.md)

## Context

The backend is Django, DRF, allauth headless, Celery, Stripe and an S3-compatible image store (SeaweedFS). The order used to be assembled from the live cart when the mobile app confirmed a payment. Permissions defaulted to open, and templates were rendered from live model objects.

## Key decisions

1. **The order is created before payment.** Starting checkout creates a `pending` order holding the priced lines, address, shipping, coupon and total, and takes the stock. Payment is created for that order's total. Fulfilment never reads the cart.
2. **One function settles a payment.** The app's confirm call, the Stripe webhook and the periodic job all end in `apply_intent` in `checkout/services/payments.py`, which applies Stripe's current state under a row lock. Repeated or out-of-order calls are harmless.
3. **`placed_at` marks a real order.** It is set once, when payment succeeds. Order lists, analytics and exports only include placed orders.
4. **A late payment is refunded.** If the reservation is already released when money arrives, the payment is refunded automatically.
5. **Cart prices are live.** The cart stores products and quantities only. Prices and discounts are calculated on read and frozen on the order.
6. **Financial records are read-only in the API.** Changes happen through named actions such as cancelling an order.
7. **Authentication is required by default.** Public endpoints opt out explicitly.
8. **Templates get plain data.** Invoice templates run in a sandbox with autoescaping, an allowlist of syntax, and dictionaries instead of models. PDFs are rendered by WeasyPrint with file and network access refused.
9. **Configuration fails closed.** With `DEBUG` off, missing secrets stop the process.

## Constraints

- Stripe calls never run while database row locks are held.
- Stripe requires a minimum charge, so a non-zero total below 0.50 USD is rejected, and a zero total skips Stripe.
- Lock order is always cart, order, payment, coupon, then products by id.
- Existing rows may violate new rules. Product, cart and shipment rows are repaired first and then fully checked. Coupon and shipping price rules are added as `NOT VALID`: they apply to new writes, not old rows.
- Client IP addresses are only trustworthy with the correct `TRUSTED_PROXY_COUNT`.

## Data model

| Model | Change |
|---|---|
| `Cart` | One active cart per user. Stored `coupon_discount` removed |
| `CartItem` | Stored `unit_price` removed |
| `Order` | `placed_at`, `reserved_until`, `currency`, buyer, address and shipping snapshots. `cancelled` status. One pending order per user |
| `OrderItem` | `product_name`, `product_sku` |
| `Payment` | Linked order is the source of truth. New states `processing`, `refund_pending`, `refunded`, `refund_failed`. Unique Stripe id |
| `CouponRedemption` | Created with the reservation and removed on release, so it counts towards limits |
| `InvoiceTemplate` | `created_by` optional. A default template is shipped |
| `NotificationHistory` | `event_key`, `status` and `sent_at`. Unique per user and event |
| `Address` | One default address per profile |

## Checkout lifecycle

| Step | Database | Stripe |
|---|---|---|
| Start | Reserve stock and coupon, create pending order and payment | Create intent with an idempotency key per order |
| Start again, same contents | Reuse the pending order | Return the same intent |
| Start again, changed contents | Release the old order, create a new one | Cancel the old intent first |
| Paid | Confirm order, create shipment, remove bought items from the cart, queue invoice | none |
| Card declined | Keep the reservation, so the customer can try another card | none |
| Abandoned | After 30 minutes, release stock and coupon, cancel order | Cancel the intent |
| Paid after release | Mark `refund_pending` | Refund with an idempotency key |
| Bank completes or refuses the refund | Mark `refunded` or `refund_failed` | none |

A job settles expired reservations every minute. Refund retries and missing invoices run every 5 minutes.

## Access rules

| Resource | Customer | Employee | Admin |
|---|---|---|---|
| Catalogue, countries, shipping methods, couriers | read active | read all | write |
| Own cart, wishlist, addresses, profile | write | write | write |
| Orders, payments, invoices, shipments | read own | read all | read all |
| Shipment dates, order notes | none | write | write |
| Cancel order | none | none | yes |
| Analytics, exports, suppliers, deliveries, templates | none | read | write where applicable |
| Coupons | apply by code | read | write |
| Roles, profile deletion | none | none | yes |

A Django superuser counts as an admin.

## Implementation plan

1. Dependencies and settings, then health endpoints, logging and shared cache.
2. Permissions, error handling and authentication.
3. Catalogue: stock service, notifications, uploads, query counts.
4. Checkout: models, migrations, services, endpoints, jobs.
5. Invoices: sandbox, default template, PDF.
6. Containers and setup guide.
7. API contract, generated clients, mobile and admin panel changes.

## Tests

Tests live in `backend/tests/` and run on PostgreSQL with a fake Stripe gateway. They cover the permission matrix, checkout races, replays, late payments, template escapes, uploads, every declared search and sort field, migrations and query counts.

## Documentation updates

`README.md`, `setup.md`, `features.md`, `AGENTS.md` and [deployment.md](../deployment.md).

## Critical files

- **New:** `checkout/services/` (carts, checkout, orders, payments, coupons, invoices, Stripe gateway), `checkout/tasks.py`, `catalog/services/inventory.py`, `docker-compose.prod.yml`, `backend/tests/`.
- **Modified entry points:** `shopdjango/settings.py`, `shopdjango/urls.py`, `checkout/views/payment.py`, `Dockerfile`, `docker-compose.yml`.
- **Modified internals:** all viewsets, `checkout/models/`, `catalog/tasks.py`, client API layers.

## Risks

1. **Migrations on existing data.** Duplicate carts and default addresses are merged first. Rehearse on a copy of the real database.
2. **Existing custom templates** may use syntax that is no longer allowed. Saving them shows the reason. Invoice creation falls back to the shipped template.
3. **The periodic job must run.** Without the scheduler, abandoned reservations are never released.
4. **Old mobile builds** are not compatible with the new contract.

## Verification

1. Install dependencies and run lint, type checks and tests.
2. Build the image, start the stack from a clean volume, and check health endpoints.
3. Run `check --deploy` with production settings.
4. Run a real Stripe test-mode payment, a webhook delivery and a refund.
5. Build the admin panel and type-check the mobile app.
