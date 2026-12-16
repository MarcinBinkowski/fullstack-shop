from datetime import date
from typing import TYPE_CHECKING

from django.conf import settings
from django.db import models

from apps.common.models import TimestampedModel
from apps.common.validators import validate_phone_number

if TYPE_CHECKING:
    from apps.profile.models.address import Address


class Profile(TimestampedModel):
    """Extended user profile with personal information."""

    class Role(models.IntegerChoices):
        ADMIN = 1
        EMPLOYEE = 2
        USER = 3

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
        help_text="Associated user account",
    )
    role = models.IntegerField(choices=Role.choices, default=Role.USER)
    first_name = models.CharField(
        max_length=150, blank=True, help_text="User's first name"
    )
    last_name = models.CharField(
        max_length=150, blank=True, help_text="User's last name"
    )
    date_of_birth = models.DateField(
        null=True, blank=True, help_text="User's date of birth"
    )
    phone_number = models.CharField(
        max_length=20,
        blank=True,
        validators=[validate_phone_number],
        help_text="Primary phone number with country code",
    )
    profile_completed = models.BooleanField(
        default=False,
        help_text="Whether profile has all required information for checkout",
    )

    class Meta:
        verbose_name = "User Profile"
        verbose_name_plural = "User Profiles"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.get_display_name()}'s profile"

    def get_display_name(self) -> str:
        """Return the full name if available, otherwise the email."""
        return self.get_full_name() or self.first_name or self.user.email

    def get_full_name(self) -> str:
        if self.first_name and self.last_name:
            return f"{self.first_name} {self.last_name}"
        return ""

    def get_age(self) -> int | None:
        if not self.date_of_birth:
            return None
        today = date.today()
        had_birthday = (today.month, today.day) >= (
            self.date_of_birth.month,
            self.date_of_birth.day,
        )
        return today.year - self.date_of_birth.year - (0 if had_birthday else 1)

    def get_default_address(self) -> "Address | None":
        """Return the default address, using prefetched addresses when present."""
        return next((a for a in self.addresses.all() if a.is_default), None)

    def get_missing_personal_fields(self) -> list[str]:
        labels = {
            "first_name": "First Name",
            "last_name": "Last Name",
            "phone_number": "Phone Number",
        }
        return [
            label for name, label in labels.items() if not getattr(self, name).strip()
        ]

    def get_missing_checkout_fields(self) -> list[str]:
        """Return the labels of everything still needed before checkout."""
        missing = self.get_missing_personal_fields()
        if self.get_default_address() is None:
            missing.append("Default Address")
        return missing

    def is_checkout_ready(self) -> bool:
        return not self.get_missing_checkout_fields()

    def update_completion_status(self) -> None:
        completed = self.is_checkout_ready()
        if self.profile_completed != completed:
            self.profile_completed = completed
            self.save(update_fields=["profile_completed", "updated_at"])
