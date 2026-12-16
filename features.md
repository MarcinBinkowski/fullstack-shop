# Features

## Catalogue
- Products with categories, tags, manufacturers, suppliers and deliveries
- Sale prices with a start and an end date
- Hidden products that customers cannot see or buy
- Image upload with a primary image and sorting. Files are checked, and image links expire
- Search, filters, sorting and paging

## Cart and checkout
- One active cart per customer, always at current prices
- One shipping address and method per order
- Checkout fixes the prices and reserves the stock before the customer pays
- Payments with Stripe, in US dollars
- Unpaid reservations are released after 30 minutes
- A payment that arrives after the release is refunded automatically
- An order is confirmed once, even when the app, Stripe and the scheduler all report the payment
- Free orders skip Stripe

## Orders
- The buyer, address, products and prices are copied into the order, so later edits do not change it
- Status follows the shipment: confirmed, shipped, delivered
- An administrator can cancel an unshipped order. Stock returns and the payment is refunded
- Internal notes for employees
- Dashboard and CSV export

## Coupons
- Fixed discount with a validity period
- Limits in total and per customer, which also count unpaid reservations

## Invoices
- A PDF invoice for every paid order
- Templates edited in the admin panel with a live preview
- Templates run in a sandbox without access to files, the network or application code

## Accounts
- Roles: Admin, Employee and User
- Profile and address book. A complete profile is needed before ordering
- Wishlist with notifications when a product is back in stock or on sale
- Notification settings and history

## Not included yet
- Email: no address verification, password reset or order messages
- Push notifications on physical devices
- Currencies other than US dollars
