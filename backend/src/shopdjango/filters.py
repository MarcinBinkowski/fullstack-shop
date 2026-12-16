"""Filtering and sorting shared by every list endpoint."""

from decimal import Decimal
from typing import Any

import django_filters
from django import forms
from django.core.exceptions import ValidationError
from django.db.models import Model, QuerySet
from django_filters import rest_framework as drf_filters
from rest_framework.filters import OrderingFilter
from rest_framework.request import Request
from rest_framework.views import APIView

MAX_DIGITS_BEFORE_POINT = 12
MAX_DIGITS_AFTER_POINT = 12


class BoundedDecimalField(forms.DecimalField):
    """A number of ordinary size.

    Django turns `-1e999999` into an integer with a million digits, which keeps a
    processor busy for a minute.
    """

    def clean(self, value: Any) -> Decimal | None:
        number: Decimal | None = super().clean(value)
        if number is None:
            return None
        exponent = int(number.as_tuple().exponent)
        if (
            number.adjusted() >= MAX_DIGITS_BEFORE_POINT
            or exponent < -MAX_DIGITS_AFTER_POINT
        ):
            raise ValidationError(self.error_messages["invalid"], code="invalid")
        return number


class BoundedNumberFilter(django_filters.NumberFilter):
    field_class = BoundedDecimalField


def bound_numbers(defaults: dict[Any, dict[str, Any]]) -> dict[Any, dict[str, Any]]:
    """Use bounded numbers wherever a filter set would choose a plain one."""
    return {
        field: (
            {**options, "filter_class": BoundedNumberFilter}
            if options["filter_class"] is django_filters.NumberFilter
            else options
        )
        for field, options in defaults.items()
    }


class ShopFilterSet(django_filters.FilterSet):
    """Base of the filter sets that are written out."""

    FILTER_DEFAULTS = bound_numbers(django_filters.FilterSet.FILTER_DEFAULTS)


class AutomaticFilterSet(drf_filters.FilterSet):
    """Base of the filter sets built from a view's `filterset_fields`."""

    FILTER_DEFAULTS = bound_numbers(drf_filters.FilterSet.FILTER_DEFAULTS)


class ShopFilterBackend(drf_filters.DjangoFilterBackend):
    filterset_base = AutomaticFilterSet


class StableOrderingFilter(OrderingFilter):
    """Sort by primary key last, so that equal rows keep their place between pages."""

    def get_ordering(
        self, request: Request, queryset: QuerySet[Model], view: APIView
    ) -> list[str] | None:
        ordering = super().get_ordering(request, queryset, view)
        if not ordering:
            return None
        fields = {name.lstrip("-") for name in ordering}
        return [*ordering] if fields & {"id", "pk"} else [*ordering, "pk"]
