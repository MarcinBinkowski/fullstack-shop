from typing import Any

from django.db import models

from apps.common.models import TimestampedModel
from apps.common.validators import validate_country_code


class Country(TimestampedModel):
    code = models.CharField(
        max_length=2,
        unique=True,
        db_index=True,
        validators=[validate_country_code],
        help_text="alpha-2 country code (e.g., PL, US, GB)",
    )
    name = models.CharField(
        max_length=100,
        help_text="Official country name in English",
    )

    class Meta:
        ordering = ["name"]
        verbose_name = "Country"
        verbose_name_plural = "Countries"
        indexes = [
            models.Index(fields=["code"]),
            models.Index(fields=["name"]),
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.code})"

    def clean(self) -> None:
        super().clean()
        if self.code:
            self.code = self.code.upper().strip()
        if self.name:
            self.name = self.name.strip()

    def save(self, *args: Any, **kwargs: Any) -> None:
        self.full_clean()
        super().save(*args, **kwargs)
