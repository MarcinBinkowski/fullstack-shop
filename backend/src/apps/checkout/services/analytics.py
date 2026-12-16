"""Sales figures for the admin dashboard and the CSV export."""

import csv
from collections.abc import Iterator
from datetime import timedelta
from decimal import Decimal
from typing import Any

from django.db.models import Count, F, Sum
from django.utils import timezone

from apps.checkout.models import Order, OrderItem
from apps.checkout.models.order import OrderQuerySet

PERIODS: dict[str, timedelta | None] = {
    "24h": timedelta(days=1),
    "7d": timedelta(days=7),
    "30d": timedelta(days=30),
    "lifetime": None,
}
TOP_ENTRIES = 50
RECENT_ORDERS = 20

CSV_COLUMNS = {
    "id": "pk",
    "order_number": "order_number",
    "placed_at": "placed_at",
    "status": "status",
    "currency": "currency",
    "subtotal": "subtotal",
    "shipping_cost": "shipping_cost",
    "coupon_discount": "coupon_discount",
    "total": "total",
    "shipping_method_name": "shipping_method_name",
    "coupon_code": "coupon_code",
    "buyer_first_name": "buyer_first_name",
    "buyer_last_name": "buyer_last_name",
    "buyer_email": "buyer_email",
    "shipping_country": "ship_country",
    "shipping_city": "ship_city",
}
FORMULA_STARTS = ("=", "+", "-", "@", "\t", "\r")


def _in_period(orders: OrderQuerySet, period: str) -> OrderQuerySet:
    length = PERIODS[period]
    return (
        orders
        if length is None
        else orders.filter(placed_at__gte=timezone.now() - length)
    )


def dashboard(period: str) -> dict[str, Any]:
    orders = _in_period(Order.objects.sold(), period)
    totals = orders.aggregate(
        count=Count("pk"), revenue=Sum("total"), used=Count("applied_coupon")
    )
    count, revenue = totals["count"], totals["revenue"] or Decimal("0.00")
    items = OrderItem.objects.filter(order__in=orders)
    items_sold = items.aggregate(quantity=Sum("quantity"))["quantity"] or 0

    def quantity_by(field: str) -> list[Any]:
        return list(
            items.filter(**{f"{field}__isnull": False})
            .values(name=F(field))
            .annotate(qty=Sum("quantity"))
            .order_by("-qty", "name")[:TOP_ENTRIES]
        )

    return {
        "period": period,
        "orders_count": count,
        "revenue": revenue,
        "avg_order": round(revenue / count, 2) if count else Decimal("0.00"),
        "items_sold": items_sold,
        "shipping_methods": {
            "entries": list(
                orders.values(name=F("shipping_method_name"))
                .annotate(count=Count("pk"))
                .order_by("-count", "name")[:TOP_ENTRIES]
            ),
            "total": count,
        },
        "products": {
            "entries": list(
                items.values("product_id", name=F("product__name"))
                .annotate(qty=Sum("quantity"), revenue=Sum("total_price"))
                .order_by("-qty", "product_id")[:TOP_ENTRIES]
            ),
            "totalQty": items_sold,
        },
        "manufacturers": quantity_by("product__manufacturer__name"),
        "tags": quantity_by("product__tags__name"),
        "coupon_usage": {"used": totals["used"], "total": count},
        "recent_orders": list(orders.order_by("-placed_at")[:RECENT_ORDERS]),
    }


class _Echo:
    """Gives each CSV line back instead of storing it."""

    def write(self, value: str) -> str:
        return value


def _csv_cell(value: Any) -> str:
    """Stop spreadsheets from running text that customers typed as a formula."""
    text = value.isoformat() if hasattr(value, "isoformat") else str(value)
    return f"'{text}" if text.startswith(FORMULA_STARTS) else text


def export_orders(period: str) -> Iterator[str]:
    """Yield the CSV line by line, so any number of orders fits in memory."""
    writer = csv.writer(_Echo())
    yield writer.writerow(CSV_COLUMNS)
    rows = (
        _in_period(Order.objects.placed(), period)
        .order_by("-placed_at")
        .values_list(*CSV_COLUMNS.values())
    )
    for row in rows.iterator(chunk_size=1000):
        yield writer.writerow([_csv_cell(value) for value in row])
