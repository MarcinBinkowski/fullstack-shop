# Production hardening: requirements

Related: [design.md](design.md), [tasks.md](tasks.md)

## Problem statement

The shop works as a demo, but it cannot safely take real customers or payments. Any customer can become an administrator, invoice templates can run code on the server, and checkout can charge a customer without creating an order or ship goods that were not paid for.

## Goals

1. No customer can gain staff rights, read staff data, or run code through any API endpoint.
2. Every successful payment ends in exactly one order or one refund, even when the app dies, retries, or pays twice.
3. The customer pays exactly the amount of the order that is shipped. Stock and coupon limits hold under concurrent checkouts.
4. The number of queries on list endpoints does not grow with the number of rows.
5. The backend refuses to start in production with missing or default secrets.
6. Each rule above is covered by an automated test.

## Non-goals

- Sending real email. Verification and password-reset emails stay disabled for now.
- Push delivery to physical devices. The simulator relay stays a development tool.
- Choosing a hosting provider, TLS certificates, backups, monitoring, or a cloud secret store.
- Multiple currencies.

## User stories

- A customer pays, and the phone loses signal. The order still appears in their history.
- Two customers try to buy the last item. One gets it. The other is told before paying.
- A customer abandons payment. The reserved item returns to stock without staff action.
- An administrator edits an invoice template and gets a clear error when it uses something that is not allowed.
- An employee exports orders and opens the file in a spreadsheet without running customer-supplied formulas.
- A developer follows the setup guide on a clean machine, and the stack starts.

## Success criteria

- The backend test suite passes on PostgreSQL, including the concurrency tests.
- `manage.py check --deploy` reports no issues under production settings.
- The dependency audit reports no known vulnerabilities in backend packages.
- Both clients compile against the regenerated API contract.

## Decisions from the owner (2026-12-15)

| Question | Answer |
|---|---|
| Currency | USD everywhere |
| Product sells out during payment | Reserve stock when payment starts, release on failure or timeout, refund late payments |
| Email | No real email sending for now |
| Version control | No git repository, backup copy only |

## Open questions

None blocking. Items that need the owner's accounts or infrastructure are listed in [tasks.md](tasks.md) under follow-ups.
