from typing import Any, ClassVar

from rest_framework import serializers

from apps.profile.models import Address, Profile
from apps.profile.permissions import ADMIN_ROLES, get_user_role

ADDRESS_FIELDS = ["address", "city", "postal_code", "country", "is_default", "label"]


class ProfileMinimalSerializer(serializers.ModelSerializer[Profile]):
    """Minimal profile serializer for address responses."""

    user_email = serializers.CharField(source="user.email", read_only=True)
    display_name = serializers.CharField(source="get_display_name", read_only=True)

    class Meta:
        model = Profile
        fields = ["id", "user_email", "display_name", "first_name", "last_name"]


class AddressDictSerializer(serializers.Serializer[Any]):
    address = serializers.CharField()
    city = serializers.CharField()
    postal_code = serializers.CharField()
    country = serializers.CharField()
    country_code = serializers.CharField()
    is_default = serializers.BooleanField()
    label = serializers.CharField()  # type: ignore[assignment]  # named like an attribute of Field, which DRF allows


class AddressSerializer(serializers.ModelSerializer[Address]):
    full_address = serializers.CharField(source="get_full_address", read_only=True)
    address_dict = AddressDictSerializer(source="get_address_dict", read_only=True)
    is_complete = serializers.BooleanField(read_only=True)
    profile = ProfileMinimalSerializer(read_only=True)

    class Meta:
        model = Address
        fields = [
            "id",
            "profile",
            *ADDRESS_FIELDS,
            "full_address",
            "address_dict",
            "is_complete",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class AddressCreateSerializer(serializers.ModelSerializer[Address]):
    profile = serializers.PrimaryKeyRelatedField(
        queryset=Profile.objects.all(),
        required=False,
        help_text=(
            "Profile to assign this address to. Admins only. "
            "Defaults to the current user's profile."
        ),
    )

    class Meta:
        model = Address
        fields = ["id", "profile", *ADDRESS_FIELDS]
        read_only_fields = ["id"]
        # Saving a new default address demotes the old one, so two are not an error.
        validators: ClassVar[list[Any]] = []

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        user = self.context["request"].user
        if "profile" not in attrs:
            attrs["profile"] = user.profile
        elif (
            attrs["profile"].user_id != user.pk
            and get_user_role(user) not in ADMIN_ROLES
        ):
            raise serializers.ValidationError(
                {"profile": "Only admins can create addresses for other people."}
            )
        return attrs


class AddressListSerializer(serializers.ModelSerializer[Address]):
    full_address = serializers.CharField(source="get_full_address", read_only=True)
    profile = ProfileMinimalSerializer(read_only=True)

    class Meta:
        model = Address
        fields = ["id", "profile", "full_address", "label", "is_default", "created_at"]


class AddressUpdateSerializer(serializers.ModelSerializer[Address]):
    class Meta:
        model = Address
        fields = ADDRESS_FIELDS
