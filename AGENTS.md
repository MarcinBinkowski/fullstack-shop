# Rules for changing this code

A shop that takes real payments. Read this before you change anything, then the [design](docs/feature-production-hardening/design.md) for the part you touch.

## Layout

- `backend/src/apps/{catalog,checkout,profile,geographic}`: models, serializers, views, and `services/` for business logic
- `backend/src/shopdjango`: settings, authentication, error format, health checks
- `backend/tests`: tests through the public API, on PostgreSQL with a fake Stripe
- `frontend/src`, `mobile/app`, `mobile/src`: clients. `src/api/generated` is generated, so never edit it

## Keep these rules

**Money and stock**
- Change stock only with `change_stock` in `catalog/services/inventory.py`, or `receive_stock` for deliveries. The one exception is the product form, which sets a counted stock on the locked row.
- Change the state of an order or payment only through `checkout/services/`. Views and tasks call services.
- Lock rows in this order: cart, order, payment, coupon, products by id.
- Never call Stripe while holding a row lock. Use an idempotency key for every call that creates something.
- Take prices from the order after checkout, never from the cart or the client.
- Put follow-up work, such as queueing a task, in `shopdjango/after_commit.py` helpers.
- Make every task safe to run twice.
- Save only the fields that were sent, on a freshly locked row, when a lost update would matter (roles, shipments, stock).

**Access**
- Endpoints need a login by default. Give every viewset explicit `permission_classes`: one from `apps/profile/permissions.py`, or `IsAuthenticated` when customers use it.
- Limit customer querysets to the customer's own rows.
- List writable serializer fields by name. Never make `role`, prices, totals, status or owner writable for customers.
- Add each new endpoint to the access lists in `tests/test_access.py`.

**Templates and files**
- Render invoice templates only with `checkout/services/invoice_templates.py`. Pass plain values, never models.
- Keep the file and network block in PDF rendering.
- Accept images only through `ProductImageSerializer`, which checks their size and real format.

**Configuration**
- Never give a secret a default outside `DEBUG`. Use `env_required`.
- Never commit `.env` files, keys or customer data.

**Performance**
- A list endpoint uses a fixed number of queries. Use `select_related`, `prefetch_related` or annotations. `tests/test_listings.py` checks it.
- Filter and sort lists with `ShopFilterBackend`, `ShopFilterSet` and `StableOrderingFilter` from `shopdjango/filters.py`. They refuse numbers of extreme size and keep pages stable.

**Clients**
- Show money as the API returns it. Do not calculate totals.
- Admin panel: no tokens in localStorage. Mobile: the session token stays in SecureStore.
- `mobile/package.json` pins `@react-navigation/core`, because Expo Router 5 relies on a package that newer versions dropped. Remove the pin together with the next Expo SDK upgrade.

## Checks

```bash
cd backend && make test && make check
cd frontend && npm run typecheck && npm test && npm run build   # the build needs VITE_API_URL=https://...
cd mobile && npm run typecheck
```

For Python tools, use the project environment (`uv run ...`), never the system Python.

## API changes

```bash
cd backend && uv sync && cd src
DEBUG=true uv run python manage.py spectacular --validate --fail-on-warn \
  --format openapi-json --file ../../shared/openapi/shop_openapi.json
cd ../../frontend && npm run generate:api && npm run typecheck
cd ../mobile && npm run generate:api && npm run typecheck
```

## Known and accepted

Do not report these as new findings. They are listed with reasons in [tasks.md](docs/feature-production-hardening/tasks.md#open-blockers-and-follow-ups).

- No email is sent, so there is no address verification or password reset.
- Hosting, TLS, backups and monitoring are described in [deployment.md](docs/deployment.md), not provided.
- `npm audit` in `mobile/` reports problems in Expo's build tools until the next SDK upgrade.
- `docker-compose.yml` has fixed development passwords, and its ports are only open to the local machine.
