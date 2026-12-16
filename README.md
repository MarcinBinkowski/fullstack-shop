# Sports Shop

An online shop: a Django REST API, a React admin panel and a React Native app for customers.

| Directory | Contents |
|---|---|
| `backend/` | Django API, background worker, Docker files |
| `frontend/` | Admin panel for employees and administrators |
| `mobile/` | Customer app (Expo) |
| `shared/openapi/` | API contract that both clients are generated from |
| `docs/` | Design and operations |

- [setup.md](setup.md): run everything locally
- [features.md](features.md): what the shop does
- [docs/deployment.md](docs/deployment.md): run it on a server
- [docs/feature-production-hardening/design.md](docs/feature-production-hardening/design.md): how payments, stock, access and templates are protected
- [AGENTS.md](AGENTS.md): rules for anyone who changes the code

## Quick start

You need Docker and Node.js 22.18 or newer.

```bash
cd backend && make up                  # API on http://localhost:8000
cd frontend && npm ci && npm run dev   # admin panel on http://localhost:3000
```

See [setup.md](setup.md) for the first administrator account, Stripe and the mobile app.

## Tech stack

- **Backend:** Django 5.2, Django REST Framework, django-allauth (headless), Celery, PostgreSQL 16, Redis, SeaweedFS (S3-compatible image store), Stripe, WeasyPrint, drf-spectacular
- **Admin panel:** React 19, TypeScript, TanStack Router and Query, React Hook Form, Zod, Tailwind CSS, shadcn/ui, Material React Table, Zustand
- **Mobile:** React Native, Expo, Expo Router, React Native Paper, Stripe React Native, SecureStore
- **API clients:** generated with Orval

## Authentication and roles

- **Admin panel:** session cookie that scripts cannot read, plus CSRF protection. Nothing is kept in localStorage.
- **Mobile app:** session token in the `X-Session-Token` header, stored in SecureStore.
- **Roles:** Admin, Employee and User. The [access table](docs/feature-production-hardening/design.md#access-rules) lists what each role can do. Every endpoint requires a login unless it opts out.

## Database schema

### Tables
- `auth_user`
- `catalog_category`
- `catalog_manufacturer`
- `catalog_notificationhistory`
- `catalog_notificationpreference`
- `catalog_product`
- `catalog_product_tags`
- `catalog_productdelivery`
- `catalog_productimage`
- `catalog_supplier`
- `catalog_tag`
- `catalog_wishlistitem`
- `checkout_cart`
- `checkout_cartitem`
- `checkout_coupon`
- `checkout_couponredemption`
- `checkout_courier`
- `checkout_invoice`
- `checkout_invoicetemplate`
- `checkout_order`
- `checkout_orderitem`
- `checkout_orderprocessingnote`
- `checkout_payment`
- `checkout_shipment`
- `checkout_shippingmethod`
- `geographic_country`
- `profile_address`
- `profile_profile`

### Entity Relationships

#### **One-to-One (1:1) Relationships**
- `User` ↔ `Profile` - Each user has exactly one profile
- `User` ↔ `NotificationPreference` - Each user has one notification preference
- `Order` ↔ `Payment` - Each order has one payment record, except free orders
- `Order` ↔ `Shipment` - Each paid order has one shipment
- `Order` ↔ `Invoice` - Each paid order has one invoice

#### **One-to-Many (1:N) Relationships**
- `User` → `Order[]` - Users can have multiple orders
- `User` → `Cart[]` - Users have one active cart, and may have older ones
- `User` → `Address[]` (via Profile) - Users can have multiple addresses
- `User` → `WishlistItem[]` - Users can have multiple wishlist items
- `User` → `CouponRedemption[]` - Users can redeem multiple coupons
- `User` → `OrderProcessingNote[]` - Staff can create multiple order notes
- `User` → `NotificationHistory[]` - Users receive multiple notifications
- `User` → `Payment[]` - Users can have multiple payments
- `User` → `InvoiceTemplate[]` - Users can create multiple invoice templates
- `Profile` → `Address[]` - Profiles can have multiple addresses
- `Category` → `Product[]` - Categories contain multiple products
- `Manufacturer` → `Product[]` - Manufacturers make multiple products
- `Product` → `ProductImage[]` - Products can have multiple images
- `Product` → `CartItem[]` - Products can be in multiple carts
- `Product` → `OrderItem[]` - Products can be in multiple orders
- `Product` → `WishlistItem[]` - Products can be wishlisted by multiple users
- `Product` → `ProductDelivery[]` - Products can have multiple delivery records
- `Product` → `NotificationHistory[]` - Products can trigger multiple notifications
- `Cart` → `CartItem[]` - Carts contain multiple items
- `Order` → `OrderItem[]` - Orders contain multiple items
- `Order` → `OrderProcessingNote[]` - Orders can have multiple processing notes
- `Order` → `CouponRedemption[]` - Orders can have coupon redemptions
- `Courier` → `ShippingMethod[]` - Couriers offer multiple shipping methods
- `Coupon` → `CouponRedemption[]` - Coupons can be redeemed multiple times
- `Coupon` → `Cart[]` - Coupons can be applied to multiple carts
- `Coupon` → `Order[]` - Coupons can be applied to multiple orders
- `ShippingMethod` → `Cart[]` - Shipping methods can be used in multiple carts
- `ShippingMethod` → `Order[]` - Shipping methods can be used in multiple orders
- `Cart` → `Order[]` - Orders remember the cart they were made from
- `Country` → `Address[]` - Countries can have multiple addresses
- `Supplier` → `ProductDelivery[]` - Suppliers can make multiple deliveries

#### **Many-to-Many (N:N) Relationships**
- `Product` ↔ `Tag` - Products can have multiple tags, tags can be on multiple products


### Rules enforced by the database

| Table | Rule |
|---|---|
| Product | Prices are positive, the price is never above the original price, and a sale starts before it ends |
| Product image | One primary image per product |
| Cart | One active cart per user. A product appears once per cart, with a quantity of at least 1 |
| Order | One unpaid order per user. Order numbers are unique |
| Payment | A Stripe payment is recorded once |
| Coupon | The discount is positive, and the start is before the end |
| Coupon redemption | Once per user, coupon and order |
| Shipping method | The price is not negative |
| Shipment | Delivered only after it was shipped |
| Address | One default address per profile |
| Invoice template | One default template. Names are unique |
| Wishlist, notification | One entry per user and product, and per user and event |

A PostgreSQL trigger derives the order status from the shipment: `shipped_at` makes it `shipped`, and `delivered_at` makes it `delivered`.

### Created automatically

- A profile and notification preferences for each new user
- A shipment and an invoice when an order is paid

## API documentation

With the backend running: `http://localhost:8000/api/schema/swagger-ui/`. In production it is only available to employees and administrators.

After an API change, regenerate the contract and both clients. [AGENTS.md](AGENTS.md#api-changes) has the commands.

## License

See [LICENSE](LICENSE).
