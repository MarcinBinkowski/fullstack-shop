"""Decides when a product change is worth telling wishlist owners about."""

import uuid

from apps.catalog.models.notification import NotificationType
from apps.catalog.models.product import Product
from shopdjango.after_commit import queue_after_commit


def _queue(product: Product, notification_type: str, event_key: str) -> None:
    queue_after_commit(
        "catalog.fan_out_product_alert", product.pk, notification_type, event_key
    )


def sale_event_key(product: Product) -> str:
    """Identify one sale, so that each person hears about it once."""
    start = product.sale_start.isoformat() if product.sale_start else "none"
    return f"sale:{product.pk}:{start}:{product.price}"


def announce_back_in_stock(product: Product) -> None:
    _queue(
        product,
        NotificationType.STOCK_AVAILABLE,
        f"stock:{product.pk}:{uuid.uuid4().hex}",
    )


def announce_sale(product: Product) -> None:
    _queue(product, NotificationType.PRICE_DROP, sale_event_key(product))
