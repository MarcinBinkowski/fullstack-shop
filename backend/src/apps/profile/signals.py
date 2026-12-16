from typing import Any

from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.catalog.models.notification import NotificationPreference
from apps.profile.models import Profile


@receiver(post_save, sender=User)
def create_user_profile(
    sender: type[User],
    instance: User,
    created: bool,
    raw: bool = False,
    **kwargs: Any,
) -> None:
    """Create the profile and notification preferences of a new user.

    Accounts made with `createsuperuser` become shop admins.
    """
    if created and not raw:
        role = Profile.Role.ADMIN if instance.is_superuser else Profile.Role.USER
        Profile.objects.create(user=instance, role=role)
        NotificationPreference.objects.create(user=instance)
