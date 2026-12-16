import django_filters
from django.db.models import QuerySet

from apps.catalog.models import Product
from shopdjango.filters import BoundedNumberFilter, ShopFilterSet


class NumberInFilter(django_filters.BaseInFilter, BoundedNumberFilter):
    """Comma-separated list of numbers. Anything else is a validation error."""


class ProductFilter(ShopFilterSet):
    """Product filters. `current_price` is the price a customer pays right now."""

    category = BoundedNumberFilter(field_name="category__id")
    category__in = NumberInFilter(field_name="category__id", lookup_expr="in")
    tags = django_filters.CharFilter(method="filter_tags")
    current_price = BoundedNumberFilter(field_name="effective_price")
    current_price__gte = BoundedNumberFilter(
        field_name="effective_price", lookup_expr="gte"
    )
    current_price__lte = BoundedNumberFilter(
        field_name="effective_price", lookup_expr="lte"
    )
    current_price__gt = BoundedNumberFilter(
        field_name="effective_price", lookup_expr="gt"
    )
    current_price__lt = BoundedNumberFilter(
        field_name="effective_price", lookup_expr="lt"
    )

    class Meta:
        model = Product
        fields = {
            "id": ["exact"],
            "name": ["exact", "icontains"],
            "slug": ["exact", "icontains"],
            "short_description": ["exact", "icontains"],
            "sku": ["exact", "icontains"],
            "price": ["exact", "gte", "lte", "gt", "lt"],
            "original_price": ["exact", "gte", "lte", "gt", "lt"],
            "stock_quantity": ["exact", "gte", "lte"],
            "is_visible": ["exact"],
            "category__name": ["exact", "icontains"],
            "manufacturer__name": ["exact", "icontains"],
            "created_at": ["exact", "gte", "lte"],
            "updated_at": ["exact", "gte", "lte"],
        }

    def filter_tags(
        self, queryset: QuerySet[Product], name: str, value: str
    ) -> QuerySet[Product]:
        """Filter products by tag slugs (comma-separated)."""
        slugs = [slug.strip() for slug in value.split(",") if slug.strip()]
        return queryset.filter(tags__slug__in=slugs).distinct() if slugs else queryset
