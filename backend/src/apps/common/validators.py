from datetime import date, datetime, timedelta

from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.utils import timezone

CLOCK_DIFFERENCE = timedelta(minutes=5)

validate_phone_number = RegexValidator(
    regex=r"^(?=(?:\D*\d){6})\+?[\d\s\-()]+$",
    message="Enter a phone number with at least 6 digits.",
)
validate_country_code = RegexValidator(
    regex=r"^[A-Z]{2}$", message="Enter a two-letter country code, such as PL."
)


def validate_not_in_future(value: date | datetime) -> None:
    latest: date | datetime = (
        timezone.now() + CLOCK_DIFFERENCE
        if isinstance(value, datetime)
        else timezone.localdate()
    )
    if value > latest:
        raise ValidationError("This cannot be in the future.", code="future")
