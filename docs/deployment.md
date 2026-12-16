# Deployment

How to run the shop on one server with `backend/docker-compose.prod.yml`. For local development, see [setup.md](../setup.md).

The repository does not include hosting, TLS certificates, backups or monitoring. This page says what each of them must do.

## Overview

| Part | Where it runs | Public address (example) |
|---|---|---|
| API | `web` container, `127.0.0.1:8000` | `https://api.example.com` |
| Product images | `storage` container, `127.0.0.1:9000` | `https://media.example.com` |
| Admin panel | Static files on any web server | `https://admin.example.com` |
| Database, Redis, worker, scheduler | Containers with no published port | none |

Keep the API and the admin panel under the same parent domain. The session cookie is `SameSite=Lax`, so a panel on an unrelated domain cannot log in.

## 1. Configuration

```bash
cd backend
cp .env.production.example .env.production
chmod 600 .env.production
```

Generate each secret separately, for example with `openssl rand -hex 32`. The containers do not start while a required value is missing.

| Variable | Required | Meaning |
|---|---|---|
| `SECRET_KEY` | yes | Signs sessions. Changing it logs everyone out |
| `ALLOWED_HOSTS` | yes | API host names, for example `api.example.com` |
| `FRONTEND_URL` | yes | Admin panel address, also the default allowed origin |
| `CORS_ALLOWED_ORIGINS`, `CSRF_TRUSTED_ORIGINS` | no | Only for more than one panel address |
| `CSRF_COOKIE_DOMAIN` | yes, when the panel and API use different host names | Shared parent domain, for example `.example.com`. Without it the panel cannot send its CSRF token |
| `POSTGRES_PASSWORD` | yes | Database password |
| `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` | yes | Credentials for the image store. Invent them. They are not AWS keys |
| `MEDIA_PUBLIC_ENDPOINT_URL` | yes | Public address of the image store |
| `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET` | yes | From the Stripe dashboard |
| `TRUSTED_PROXY_COUNT` | no, 1 | Number of proxies in front of the API. See below |
| `CHECKOUT_RESERVATION_MINUTES` | no, 30 | How long stock is held while a customer pays |
| `WEB_PORT`, `MEDIA_PORT` | no, 8000 and 9000 | Local ports for the proxy |
| `SHOP_IMAGE` | no | Image name and tag. Use a new tag per release to make rollback possible |

## 2. TLS proxy

Put a proxy such as nginx or Caddy in front of both ports.

- **API:** the proxy must overwrite `X-Forwarded-For` with the client address, and `X-Forwarded-Proto` with the scheme. It must not append to values sent by the client. Login throttling and the HTTPS check trust these headers.
- **Images:** the proxy must pass the `Host` header unchanged. It is part of the signature in each image address.
- Allow request bodies of at least 11 MB on the API, because product images can be 10 MB.
- With a second proxy or CDN in front, set `TRUSTED_PROXY_COUNT` to the real number. If it is too high, clients can fake their address. If it is too low, all clients share one limit.

nginx example for the API:

```nginx
location / {
    proxy_pass http://127.0.0.1:8000;
    proxy_set_header Host $host;
    proxy_set_header X-Forwarded-For $remote_addr;
    proxy_set_header X-Forwarded-Proto $scheme;
    client_max_body_size 11m;
}
```

The API sends an HSTS header that covers subdomains for a year and is marked for preload. Every subdomain of the API host must therefore support HTTPS. Set `SECURE_HSTS_SECONDS` in the `environment` block of the compose file to a small number for the first days if you are not sure.

## 3. Start

```bash
docker compose -f docker-compose.prod.yml --env-file .env.production up -d --build
docker compose -f docker-compose.prod.yml --env-file .env.production exec web python manage.py createsuperuser
curl https://api.example.com/readyz
```

Database migrations run before the API starts. A superuser is a shop administrator and can give other users a role in the admin panel.

A new database has no countries, couriers or shipping methods. Add them in the admin panel, because customers cannot check out without them.

`/healthz` says that the process runs. `/readyz` also checks the database and Redis, so use it for monitoring.

## 4. Stripe

Create a webhook endpoint in the Stripe dashboard:

- Address: `https://api.example.com/api/checkout/stripe/webhook/`
- Events: `payment_intent.succeeded`, `payment_intent.processing`, `payment_intent.payment_failed`, `payment_intent.canceled`, `refund.updated`, `refund.failed`

Copy its signing secret to `STRIPE_WEBHOOK_SECRET`. Make a test-mode payment, a declined payment and a cancelled order before you switch to live keys.

## 5. Admin panel

```bash
cd frontend
npm ci
VITE_API_URL=https://api.example.com npm run build
```

Serve `frontend/dist` as static files and return `index.html` for unknown paths. Send these headers, with your own addresses:

```text
Content-Security-Policy: default-src 'none'; script-src 'self'; worker-src 'self' blob:; style-src 'self' 'unsafe-inline'; font-src 'self' data:; img-src 'self' data: blob: https://media.example.com; connect-src https://api.example.com; frame-src 'self' blob:; base-uri 'none'; form-action 'self'; frame-ancestors 'none'
X-Content-Type-Options: nosniff
Referrer-Policy: same-origin
Strict-Transport-Security: max-age=31536000
```

## 6. Mobile app

Set `EXPO_PUBLIC_API_URL` and `EXPO_PUBLIC_STRIPE_PUBLISHABLE_KEY` for the release build. Both end up inside the app, so never put a secret key there. A release build refuses an address that is not HTTPS. Before a store release, also:

- replace the `com.anonymous.ReactNativeShop` identifiers in `mobile/app.json`
- add the icon and splash images that `app.json` refers to in `mobile/assets/images/`

## Operations

**Scheduler.** Run exactly one `beat` container and at least one `worker`. They release unpaid reservations, retry refunds and create missing invoices. If they stop, reserved stock stays reserved.

**What to watch.** `/readyz`, container restarts, disk space, log lines at `ERROR`, and payments in `refund_failed`. The bank refused those refunds, so return the money in the Stripe dashboard or by bank transfer. A refund can stay in `refund_pending` for days while the bank processes it.

**Backups.** Back up the database and the images every day, and store copies on another machine:

```bash
docker compose -f docker-compose.prod.yml --env-file .env.production exec -T db pg_dump -U shop -Fc shop > shop.dump
```

The images are in the `storage-data` volume. Practise a restore before you need one.

**Upgrades.** Back up first, then build with a new `SHOP_IMAGE` tag and run the start command again. To roll back, start the previous tag. If the release changed the database, restore the backup too.

**Scaling past one server.** Use a managed PostgreSQL, Redis and S3 service, and change the matching variables. Redis needs a private network, because it has no password here.

## Moving data from the first version of the shop

1. Stop the old containers and dump the old database.
2. Restore the dump into an empty new database on a test machine, and run `python manage.py migrate` there. The migrations merge duplicate carts and default addresses, repair invalid prices and dates, and copy buyer details into old orders. A pending order without a completed payment is cancelled, so it cannot be shipped. If two orders share one Stripe payment, the migration stops and names it, because a person has to decide which order is right.
3. Compare a few orders, carts and products with the old system. Then repeat with the real database.
4. Run `python manage.py settle_old_payments` to list payments that the old version left without an order. Then run it again with `--apply` and the numbers of the payments to close, for example `--apply 12 15`. It refunds the paid ones in full and cancels the unpaid ones. Leave out any that you have already fulfilled by hand.
5. Copy the files from the old `product-images` bucket to the new one under the same names, with any S3 client.
6. Change every password and key that the old version used, and remove the demo accounts. Their passwords were published in the old README.
7. Release the new mobile app. Old builds cannot talk to this API.
