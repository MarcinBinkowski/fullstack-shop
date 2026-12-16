# Production hardening: tasks

Related: [requirements.md](requirements.md), [design.md](design.md)

Legend: ⬜ todo · 🟡 in progress · ✅ done · ⏭ skipped/deferred

## Phase 1: backend

| # | Item | Status | Notes |
|---|---|---|---|
| 1 | Settings, health checks, logging, shared cache | ✅ | Missing secrets stop the process |
| 2 | Permissions, authentication, error format | ✅ | Login required by default |
| 3 | Stock service, notifications, uploads, query counts | ✅ | |
| 4 | Checkout, payments, refunds, periodic jobs | ✅ | |
| 5 | Invoice sandbox and PDF | ✅ | WeasyPrint, no file or network access |
| 6 | Data repair and constraints | ✅ | Not rehearsed on a copy of the real database |

## Phase 2: clients, containers and documents

| # | Item | Status | Notes |
|---|---|---|---|
| 7 | API contract and generated clients | ✅ | |
| 8 | Admin panel | ✅ | |
| 9 | Mobile app | ✅ | Run on an iPhone simulator, see row 23 |
| 10 | Development and production containers | ✅ | |
| 11 | Guides and rules for contributors | ✅ | |

## Phase 3: verification

| # | Item | Status | Notes |
|---|---|---|---|
| 12 | Backend tests, lint, types, dependency audit | ✅ | 379 tests, no known vulnerabilities |
| 13 | Production stack from an empty volume, `check --deploy` | ✅ | |
| 14 | Admin panel tests, build and browser check of every section | ✅ | 44 tests, no known vulnerabilities |
| 15 | Mobile type check and release bundles | ✅ | iOS and Android |
| 16 | Real Stripe test payment, webhook and refund | ⬜ | Needs the owner's Stripe keys |
| 17 | Independent final review | ✅ | Payments, stock, permissions and checkout migrations only. Ten findings: eight fixed, two need no change |

## Phase 4: everyday use

| # | Item | Status | Notes |
|---|---|---|---|
| 18 | Limits on unusual input: extreme filter numbers, quantities, stock, dates, phone numbers, country codes | ✅ | `tests/test_input_limits.py` |
| 19 | Lists keep their order between pages | ✅ | `StableOrderingFilter` |
| 20 | Admin panel: clear messages, search and filters from any page, buttons always visible, edits kept during a reload | ✅ | Checked in a browser |
| 21 | Admin panel: changing only a user's role is saved | ✅ | Checked in a browser |
| 22 | Mobile app: cart, forms, dialogs, loading and error states | ✅ | Type check and release bundles only |
| 23 | Mobile app on an iOS simulator | ✅ | Run in Expo Go on 2026-12-16, from sign-up to the pay button. A real payment and a standalone build are still to do |
| 24 | Independent review of this phase | ✅ | 19 findings: 16 fixed, 3 left, see below |

Left as they are: two staff members who create manufacturers with nearly the same name at the same moment (one has to retry), filters that refuse ids of a trillion and more, and the page address kept in the login link after signing out.

## Open blockers and follow-ups

- **Before launch, owner:** run item 16, and rehearse the migrations on a copy of the real database.
- **Before launch, owner:** hosting, TLS, backups and monitoring. See [deployment.md](../deployment.md).
- **Before launch, owner:** change the old database password, and remove the demo accounts.
- **Before a store release:** app identifiers, icon and splash images, and a test on real devices.
- **Email:** verification and password reset need an email provider.
- **Push to physical devices:** not built.
- **Expo SDK upgrade:** clears the remaining `npm audit` reports in the mobile build tools. The reported `decode-uri-component` problem is not reachable, because Expo Router replaces the only function that uses it.
- **Personal data:** there is no export or anonymisation of a customer's data yet.

## Decisions log

- 2026-12-15: US dollars everywhere. Stock is reserved when payment starts, and late payments are refunded.
- 2026-12-15: No real email for now. No git repository, backup copy only.
- 2026-12-15: SeaweedFS stores the images, and WeasyPrint renders the PDFs.
- 2026-12-15: A declined card keeps the reservation until it expires, so the customer can retry.
- 2026-12-15: A refund that the bank refuses is not repeated automatically. It is shown as `refund_failed`.
- 2026-12-15: `@react-navigation/core` is pinned to 7.12.1, because Expo Router 5 needs a package that newer versions dropped.
- 2026-12-16: The backend runs on Python 3.12. Package versions did not change.
- 2026-12-16: One order is limited to $999,999.99, the largest single payment that Stripe accepts, and to 1,000 units of each product.
- 2026-12-16: Deliveries and the product form stop at 1,000,000,000 units in stock, so that returned units always fit.
- 2026-12-16: `Order.notes` and the unused Stripe columns on `Payment` stay, because existing rows may use them.
