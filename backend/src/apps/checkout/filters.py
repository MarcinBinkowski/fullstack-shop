import django_filters

from apps.checkout.models import Order
from shopdjango.filters import ShopFilterSet


class OrderFilter(ShopFilterSet):
    """Order filters. Addresses are the ones stored with the order."""

    address = django_filters.CharFilter(
        field_name="ship_address", lookup_expr="icontains"
    )
    city = django_filters.CharFilter(field_name="ship_city", lookup_expr="icontains")
    postal_code = django_filters.CharFilter(
        field_name="ship_postal_code", lookup_expr="icontains"
    )
    country = django_filters.CharFilter(
        field_name="ship_country", lookup_expr="icontains"
    )

    class Meta:
        model = Order
        fields = {
            "id": ["exact"],
            "status": ["exact"],
            "user": ["exact"],
            "created_at": ["gte", "lte"],
            "placed_at": ["gte", "lte"],
        }
