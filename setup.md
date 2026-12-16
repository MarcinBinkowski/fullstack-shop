# Local setup

This guide runs the whole shop on your own computer. To run it on a server, see [docs/deployment.md](docs/deployment.md).

## What you need

- Docker Desktop
- Node.js 22.18 or newer
- For the mobile app: Xcode (macOS) or Android Studio
- For backend development outside Docker: [uv](https://docs.astral.sh/uv/)

## 1. Backend

```bash
cd backend
make up
```

This builds and starts everything: the API, database, Redis, image store, worker and scheduler. The database tables and the image bucket are created for you.

| Address | What |
|---|---|
| `http://localhost:8000/api/schema/swagger-ui/` | API documentation |
| `http://localhost:8000/admin/` | Django admin |
| `localhost:5432` | PostgreSQL. Database `shopdjango`, user `admin`, password `secret` |
| `localhost:9000` | Image store |

All ports are only reachable from your own computer. The passwords in `docker-compose.yml` are for development only.

`make up` works without any configuration. To use Stripe, copy `backend/.env.example` to `backend/.env` and edit it.

### First administrator

```bash
docker compose exec web python manage.py createsuperuser
```

Sign in to the admin panel with the email and password you enter.

### First data

A new database is empty. In the admin panel, add at least one country, courier, shipping method, category and product. Customers cannot check out without them.

### Other commands

| Command | What it does |
|---|---|
| `make down` | Stop everything and keep the data |
| `docker compose down -v` | Stop everything and delete the data |
| `make test` | Run the tests in a container |
| `make check` | Run lint, types and the dependency audit. Needs `uv` |

## 2. Admin panel

```bash
cd frontend
npm ci
npm run dev
```

Open `http://localhost:3000`. Only employees and administrators can sign in.

The panel uses `http://localhost:8000` as the API address. To change it, copy `.env.example` to `.env`.

## 3. Mobile app

```bash
cd mobile
npm ci
cp .env.example .env
npm run ios       # or: npm run android
```

`app.json` refers to an icon and splash images in `mobile/assets/images/`. They are not in this repository, and the native build needs them: `icon.png`, `adaptive-icon.png`, `splash-icon.png` and `favicon.png`.

On an Android emulator, let the app reach the services on your computer:

```bash
adb reverse tcp:8000 tcp:8000
adb reverse tcp:9000 tcp:9000
```

Push notifications only work in the iOS simulator on a Mac. `make up` starts a small relay for them.

## 4. Stripe test payments

1. Create a [Stripe](https://stripe.com/) account and open Developers, API keys.
2. Put the secret key (`sk_test_...`) in `backend/.env` as `STRIPE_SECRET_KEY`.
3. Put the publishable key (`pk_test_...`) in `mobile/.env` as `EXPO_PUBLIC_STRIPE_PUBLISHABLE_KEY`.
4. Run `make up` again and restart the app.

Pay with card `4242 4242 4242 4242`, any future date and any CVC.

The app confirms a payment itself, so webhooks are optional here. To test them with the Stripe CLI:

```bash
stripe listen --forward-to localhost:8000/api/checkout/stripe/webhook/
```

Put the `whsec_...` value it prints in `backend/.env` as `STRIPE_WEBHOOK_SECRET`.

Without Stripe keys, checkout answers that payments are unavailable. Free orders, such as a fully discounted cart, still work.

## Problems

- **A port is in use.** Stop the other program. The ports are 3000, 5432, 6379, 8000 and 9000.
- **Too many login attempts.** Wait a few minutes. The limit is counted per address and account.
- **Images do not load on a phone.** `localhost` is the phone itself there. Use a simulator or the `adb reverse` commands above.
