from itertools import chain, count
from typing import Any

from django.db import models
from django.utils.text import slugify

from apps.common.models import TimestampedModel


class Manufacturer(TimestampedModel):
    """Product manufacturer for organizing products by brand."""

    name = models.CharField(max_length=100, unique=True, help_text="Manufacturer name")
    slug = models.SlugField(
        max_length=100, unique=True, help_text="URL-friendly version of the name"
    )
    description = models.TextField(blank=True, help_text="Manufacturer description")
    website = models.CharField(
        max_length=200, blank=True, help_text="Manufacturer website URL"
    )
    is_active = models.BooleanField(
        default=True, help_text="Whether products can be given this manufacturer"
    )

    class Meta:
        verbose_name_plural = "manufacturers"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name

    def _free_slug(self) -> str:
        """Make a slug from the name. Different names can give the same one."""
        base = slugify(self.name)[:90] or "manufacturer"
        taken = set(
            Manufacturer.objects.filter(slug__startswith=base).values_list(
                "slug", flat=True
            )
        )
        candidates = chain([base], (f"{base}-{number}" for number in count(2)))
        return next(slug for slug in candidates if slug not in taken)

    def save(self, *args: Any, **kwargs: Any) -> None:
        if not self.slug:
            self.slug = self._free_slug()
        super().save(*args, **kwargs)
