from typing import Any

from django.db import models, transaction

from apps.common.models import TimestampedModel
from apps.geographic.models import Country
from apps.profile.models.profile import Profile


class Address(TimestampedModel):
    """Address model for user addresses."""

    profile = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        related_name="addresses",
        help_text="Profile who owns this address",
    )

    address = models.CharField(
        max_length=255,
        help_text="Street address, apartment, unit, etc.",
    )
    city = models.CharField(
        max_length=100,
        help_text="City name",
    )
    postal_code = models.CharField(
        max_length=20,
        help_text="ZIP code or postal code",
    )
    country = models.ForeignKey(
        Country,
        on_delete=models.PROTECT,
        related_name="addresses",
        help_text="Country for this address",
    )
    is_default = models.BooleanField(
        default=False,
        help_text="Whether this is the default address",
    )
    label = models.CharField(
        max_length=50,
        blank=True,
        help_text="Optional label like 'Home', 'Office', etc.",
    )

    class Meta:
        verbose_name = "Address"
        verbose_name_plural = "Addresses"
        ordering = ["-is_default", "-created_at"]

        indexes = [
            models.Index(fields=["profile", "is_default"]),
            models.Index(fields=["country"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["profile"],
                condition=models.Q(is_default=True),
                name="unique_default_address_per_profile",
            )
        ]

    def __str__(self) -> str:
        prefix = f"({self.label}) " if self.label else ""
        return f"{prefix}{self.address}, {self.city}"

    def get_full_address(self) -> str:
        address_parts = [self.address, self.city, self.postal_code, self.country.name]
        return ", ".join(address_parts)

    def get_address_dict(self) -> dict[str, str | bool]:
        """Get address as a dictionary for APIs or templates."""
        return {
            "address": self.address,
            "city": self.city,
            "postal_code": self.postal_code,
            "country": self.country.name,
            "country_code": self.country.code,
            "is_default": self.is_default,
            "label": self.label,
        }

    def is_complete(self) -> bool:
        return all(
            value.strip() for value in (self.address, self.city, self.postal_code)
        )

    def save(self, *args: Any, **kwargs: Any) -> None:
        """Save the address and keep exactly one default per profile.

        The profile row is locked so that parallel saves cannot both become the
        default. A profile's first address becomes the default automatically.
        """
        with transaction.atomic():
            profile = Profile.objects.select_for_update().get(pk=self.profile_id)
            others = Address.objects.filter(profile=profile).exclude(pk=self.pk)
            if self.is_default:
                others.filter(is_default=True).update(is_default=False)
            elif not others.filter(is_default=True).exists():
                self.is_default = True
            super().save(*args, **kwargs)
            profile.update_completion_status()

    def delete(self, *args: Any, **kwargs: Any) -> tuple[int, dict[str, int]]:
        """Delete the address and promote the newest remaining one if needed."""
        with transaction.atomic():
            profile = Profile.objects.select_for_update().get(pk=self.profile_id)
            result = super().delete(*args, **kwargs)
            remaining = Address.objects.filter(profile=profile)
            if not remaining.filter(is_default=True).exists():
                newest = remaining.order_by("-created_at").first()
                if newest is not None:
                    Address.objects.filter(pk=newest.pk).update(is_default=True)
            profile.update_completion_status()
        return result
