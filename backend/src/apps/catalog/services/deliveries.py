"""Supplier deliveries and the stock they bring in."""

from typing import Any

from django.db import transaction
from rest_framework.exceptions import NotFound

from apps.catalog.models import ProductDelivery
from apps.catalog.services.inventory import change_stock, receive_stock


def _lock_delivery(delivery_id: int) -> ProductDelivery:
    """Another request may have deleted the delivery since it was looked up."""
    delivery = (
        ProductDelivery.objects.select_for_update().filter(pk=delivery_id).first()
    )
    if delivery is None:
        raise NotFound
    return delivery


def create_delivery(**fields: Any) -> ProductDelivery:
    with transaction.atomic():
        delivery = ProductDelivery.objects.create(**fields)
        receive_stock(delivery.product_id, delivery.quantity)
    return delivery


def update_delivery(delivery_id: int, **fields: Any) -> ProductDelivery:
    """Correct a delivery and move stock by the difference."""
    with transaction.atomic():
        delivery = _lock_delivery(delivery_id)
        deltas = {delivery.product_id: -delivery.quantity}
        for name, value in fields.items():
            setattr(delivery, name, value)
        delivery.save()
        deltas[delivery.product_id] = (
            deltas.get(delivery.product_id, 0) + delivery.quantity
        )
        for product_id, delta in sorted(deltas.items()):
            if delta:
                receive_stock(product_id, delta)
    return delivery


def delete_delivery(delivery_id: int) -> None:
    """Remove a delivery and take its units back out of stock."""
    with transaction.atomic():
        delivery = _lock_delivery(delivery_id)
        change_stock(delivery.product_id, -delivery.quantity)
        delivery.delete()
