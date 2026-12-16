from rest_framework import serializers

from apps.catalog.models import NotificationHistory, NotificationPreference
from shopdjango.utils import presign_download


class NotificationPreferenceSerializer(
    serializers.ModelSerializer[NotificationPreference]
):
    user_email = serializers.CharField(source="user.email", read_only=True)

    class Meta:
        model = NotificationPreference
        fields = [
            "id",
            "user_email",
            "stock_alerts_enabled",
            "price_drop_alerts_enabled",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class NotificationHistorySerializer(serializers.ModelSerializer[NotificationHistory]):
    product_name = serializers.CharField(source="product.name", read_only=True)
    product_image = serializers.SerializerMethodField()

    class Meta:
        model = NotificationHistory
        fields = [
            "id",
            "product",
            "product_name",
            "product_image",
            "notification_type",
            "title",
            "body",
            "status",
            "sent_at",
            "created_at",
        ]
        read_only_fields = fields

    def get_product_image(self, obj: NotificationHistory) -> str | None:
        image = obj.product.primary_image
        return presign_download(image.image.name) if image else None
