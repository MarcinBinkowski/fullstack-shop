import logging
from typing import Any, ClassVar

from django.db import transaction
from rest_framework import serializers

from apps.common.validators import validate_not_in_future
from apps.profile.models import Profile

logger = logging.getLogger(__name__)

PERSONAL_FIELDS = ["first_name", "last_name", "date_of_birth", "phone_number"]


class ProfileListSerializer(serializers.ModelSerializer[Profile]):
    display_name = serializers.CharField(read_only=True, source="get_display_name")
    user_email = serializers.CharField(read_only=True, source="user.email")

    class Meta:
        model = Profile
        fields = [
            "id",
            "first_name",
            "last_name",
            "display_name",
            "user_email",
            "role",
            "profile_completed",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class ProfileSerializer(serializers.ModelSerializer[Profile]):
    """Full representation of a profile. Never used for writing."""

    display_name = serializers.CharField(read_only=True, source="get_display_name")
    full_name = serializers.CharField(read_only=True, source="get_full_name")
    age = serializers.IntegerField(read_only=True, source="get_age", allow_null=True)
    is_checkout_ready = serializers.BooleanField(read_only=True)
    missing_checkout_fields = serializers.ListField(
        child=serializers.CharField(),
        read_only=True,
        source="get_missing_checkout_fields",
    )

    class Meta:
        model = Profile
        fields = [
            "id",
            *PERSONAL_FIELDS,
            "role",
            "profile_completed",
            "display_name",
            "full_name",
            "age",
            "is_checkout_ready",
            "missing_checkout_fields",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class ProfileSelfUpdateSerializer(serializers.ModelSerializer[Profile]):
    """Fields a person may change on a profile. The role is not one of them."""

    class Meta:
        model = Profile
        fields = PERSONAL_FIELDS
        extra_kwargs: ClassVar[dict[str, Any]] = {
            "date_of_birth": {"validators": [validate_not_in_future]}
        }

    def update(self, instance: Profile, validated_data: dict[str, Any]) -> Profile:
        """Write only the fields that were sent, so an edit cannot undo a role change."""
        with transaction.atomic():
            profile = (
                Profile.objects.select_for_update(of=("self",))
                .select_related("user")
                .get(pk=instance.pk)
            )
            previous_role = profile.role
            for name, value in validated_data.items():
                setattr(profile, name, value)
            profile.save(update_fields=[*validated_data, "updated_at"])
            profile.update_completion_status()
        if profile.role != previous_role:
            logger.warning(
                "Role changed for user %s from %s to %s by user %s",
                profile.user_id,
                previous_role,
                profile.role,
                self.context["request"].user.pk,
            )
        return profile


class ProfileAdminUpdateSerializer(ProfileSelfUpdateSerializer):
    """Adds role changes. Only reachable by admins."""

    class Meta(ProfileSelfUpdateSerializer.Meta):
        fields = [*PERSONAL_FIELDS, "role"]

    def validate_role(self, value: int) -> int:
        actor = self.context["request"].user
        if (
            self.instance is not None
            and self.instance.user_id == actor.pk
            and self.instance.role != value
        ):
            raise serializers.ValidationError("You cannot change your own role.")
        return value


class CheckoutStatusSerializer(serializers.Serializer[Any]):
    is_checkout_ready = serializers.BooleanField()
    missing_fields = serializers.ListField(child=serializers.CharField())
