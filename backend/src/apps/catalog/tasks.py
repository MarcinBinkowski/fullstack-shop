import logging
from datetime import timedelta
from typing import Any

import requests
from celery import Task, shared_task
from django.utils import timezone

from apps.catalog.models import Product, WishlistItem
from apps.catalog.models.notification import NotificationHistory, NotificationType
from apps.catalog.services.alerts import sale_event_key
from apps.catalog.services.notification_service import PushRelayClient

logger = logging.getLogger(__name__)

BATCH_SIZE = 500
SALE_LOOKBACK = timedelta(days=1)
PREFERENCE_FIELDS = {
    NotificationType.STOCK_AVAILABLE: "stock_alerts_enabled",
    NotificationType.PRICE_DROP: "price_drop_alerts_enabled",
}


def _is_cheaper(product: Product) -> bool:
    """A sale may be scheduled without lowering the price."""
    return product.current_price < product.original_price


def _compose(product: Product, notification_type: str) -> tuple[str, str]:
    if notification_type == NotificationType.STOCK_AVAILABLE:
        return (
            "Back in stock",
            f"{product.name} is available again. Get it before it's gone!",
        )
    savings = product.original_price - product.current_price
    return (
        "Price drop",
        f"{product.name} is now ${product.current_price} "
        f"(was ${product.original_price}). Save ${savings}!",
    )


@shared_task(name="catalog.fan_out_product_alert")
def fan_out_product_alert(
    product_id: int, notification_type: str, event_key: str
) -> None:
    """Create one notification per interested person and queue each delivery.

    Running it again for the same event creates nothing new. A sale that has been
    replaced since is skipped, because the new one is announced by itself.
    """
    product = Product.objects.filter(pk=product_id, is_visible=True).first()
    if product is None:
        return
    if notification_type == NotificationType.PRICE_DROP and (
        not _is_cheaper(product) or event_key != sale_event_key(product)
    ):
        return

    title, body = _compose(product, notification_type)
    preference = PREFERENCE_FIELDS[NotificationType(notification_type)]
    user_ids = WishlistItem.objects.filter(
        product=product,
        user__is_active=True,
        **{f"user__notification_preference__{preference}": True},
    ).values_list("user_id", flat=True)
    NotificationHistory.objects.bulk_create(
        (
            NotificationHistory(
                user_id=user_id,
                product=product,
                notification_type=notification_type,
                title=title,
                body=body,
                event_key=event_key,
            )
            for user_id in user_ids.iterator(chunk_size=BATCH_SIZE)
        ),
        batch_size=BATCH_SIZE,
        ignore_conflicts=True,
    )
    pending = NotificationHistory.objects.filter(
        event_key=event_key, status=NotificationHistory.DeliveryStatus.PENDING
    ).values_list("pk", flat=True)
    for history_id in pending.iterator(chunk_size=BATCH_SIZE):
        deliver_notification.delay(history_id)


@shared_task(name="catalog.deliver_notification", bind=True, max_retries=5)
def deliver_notification(self: "Task[Any, None]", history_id: int) -> None:
    """Deliver one notification, retrying with growing delays."""
    status = NotificationHistory.DeliveryStatus
    history = (
        NotificationHistory.objects.select_related("product")
        .filter(pk=history_id, status=status.PENDING)
        .first()
    )
    if history is None:
        return

    client = PushRelayClient()
    if not client.is_configured:
        history.status = status.SKIPPED
        history.save(update_fields=["status", "updated_at"])
        return

    try:
        client.send(
            title=history.title,
            body=history.body,
            data={
                "type": history.notification_type,
                "product_id": history.product_id,
                "product_name": history.product.name,
                "notification_uuid": f"{history.event_key}:{history.user_id}",
            },
        )
    except requests.RequestException as exc:
        if self.request.retries >= (self.max_retries or 0):
            logger.error("Giving up on notification %s: %s", history_id, exc)
            history.status = status.FAILED
            history.save(update_fields=["status", "updated_at"])
            return
        raise self.retry(exc=exc, countdown=2**self.request.retries * 10) from exc

    history.status = status.SENT
    history.sent_at = timezone.now()
    history.save(update_fields=["status", "sent_at", "updated_at"])


@shared_task(name="catalog.announce_started_sales")
def announce_started_sales() -> None:
    """Announce sales that began on schedule, without anyone saving the product."""
    now = timezone.now()
    started = Product.objects.filter(
        is_visible=True, sale_start__gte=now - SALE_LOOKBACK, sale_start__lte=now
    )
    for product in started.iterator():
        event_key = sale_event_key(product)
        if (
            _is_cheaper(product)
            and not NotificationHistory.objects.filter(event_key=event_key).exists()
        ):
            fan_out_product_alert.delay(
                product.pk, NotificationType.PRICE_DROP, event_key
            )
