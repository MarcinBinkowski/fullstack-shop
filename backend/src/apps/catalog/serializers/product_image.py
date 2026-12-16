from typing import Any, ClassVar

from django.conf import settings
from django.core.files.uploadedfile import UploadedFile
from rest_framework import serializers

from apps.catalog.models import ProductImage
from shopdjango.utils import presign_download

# MPO is a JPEG that some phones save with a second picture behind the first.
EXTENSION_BY_FORMAT = {
    "JPEG": ".jpg",
    "MPO": ".jpg",
    "PNG": ".png",
    "WEBP": ".webp",
}


class ProductImageSerializer(serializers.ModelSerializer[ProductImage]):
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = ProductImage
        fields = [
            "id",
            "product",
            "image",
            "image_url",
            "is_primary",
            "sort_order",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]
        extra_kwargs = {"image": {"write_only": True}}
        # Saving a new primary image demotes the old one, so two are not an error.
        validators: ClassVar[list[Any]] = []

    def get_image_url(self, obj: ProductImage) -> str | None:
        return presign_download(obj.image.name)

    def validate_image(self, value: "UploadedFile[bytes]") -> "UploadedFile[bytes]":
        """Accept common photo formats within size limits.

        Pillow has already decoded the header, so the format is the real one and
        the stored extension is derived from it rather than from the file name.
        """
        if value.size is None or value.size > settings.PRODUCT_IMAGE_MAX_BYTES:
            raise serializers.ValidationError("The image must be at most 10 MB.")
        picture = value.image  # type: ignore[attr-defined]  # set by Django's ImageField validation
        extension = EXTENSION_BY_FORMAT.get(picture.format)
        if extension is None:
            raise serializers.ValidationError("Use a JPEG, PNG or WebP image.")
        width, height = picture.size
        if width * height > settings.PRODUCT_IMAGE_MAX_PIXELS:
            raise serializers.ValidationError("The image dimensions are too large.")
        value.name = f"image{extension}"
        return value

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        limit = settings.PRODUCT_IMAGE_MAX_PER_PRODUCT
        if self.instance is None and attrs["product"].images.count() >= limit:
            raise serializers.ValidationError(
                f"A product can have at most {limit} images."
            )
        return attrs


class ProductImageUpdateSerializer(serializers.ModelSerializer[ProductImage]):
    class Meta:
        model = ProductImage
        fields = ["is_primary", "sort_order"]
