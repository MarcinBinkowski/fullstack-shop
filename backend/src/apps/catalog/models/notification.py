from django.conf import settings
from django.db import models

from apps.catalog.models.product import Product
from apps.common.models import TimestampedModel


class NotificationPreference(TimestampedModel):
    """Model for user notification preferences."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notification_preference",
        help_text="User who owns these preferences",
    )

    stock_alerts_enabled = models.BooleanField(
        default=False,
        help_text="Receive alerts when out-of-stock wishlist items become available",
    )
    price_drop_alerts_enabled = models.BooleanField(
        default=False, help_text="Receive alerts when wishlist items go on sale"
    )

    class Meta:
        verbose_name = "Notification Preference"
        verbose_name_plural = "Notification Preferences"

    def __str__(self) -> str:
        return f"{self.user.email} - Notifications"


class NotificationType(models.TextChoices):
    STOCK_AVAILABLE = "stock_available", "Stock Available"
    PRICE_DROP = "price_drop", "Price Drop"


class NotificationHistory(TimestampedModel):
    """One notification for one person, together with its delivery state."""

    class DeliveryStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        SENT = "sent", "Sent"
        FAILED = "failed", "Failed"
        SKIPPED = "skipped", "Skipped"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notification_history",
        help_text="User who received notification",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="notification_history",
        help_text="Product the notification was about",
    )
    notification_type = models.CharField(
        max_length=20,
        choices=NotificationType.choices,
        help_text="Type of notification sent",
    )

    title = models.CharField(max_length=255, help_text="Notification title")
    body = models.TextField(help_text="Notification body text")
    event_key = models.CharField(
        max_length=150,
        null=True,
        blank=True,
        help_text="Identifies the event, so that each person is told only once",
    )
    status = models.CharField(
        max_length=10,
        choices=DeliveryStatus.choices,
        default=DeliveryStatus.PENDING,
        help_text="Delivery state",
    )
    sent_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Notification History"
        verbose_name_plural = "Notification History"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "created_at"]),
            models.Index(fields=["product", "notification_type"]),
            models.Index(fields=["event_key", "status"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "event_key"], name="unique_notification_per_event"
            )
        ]

    def __str__(self) -> str:
        return f"{self.user.email} - {self.title}"
