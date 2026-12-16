import uuid
from pathlib import PurePath
from typing import Any

from django.db import models, transaction
from django.db.models.signals import post_delete
from django.dispatch import receiver

from apps.catalog.models.product import Product
from apps.common.models import TimestampedModel
from shopdjango.after_commit import run_after_commit


def product_image_path(instance: "ProductImage", filename: str) -> str:
    """Store uploads under a random name, never under the one sent by the client."""
    return f"products/{uuid.uuid4().hex}{PurePath(filename).suffix.lower()}"


class ProductImage(TimestampedModel):
    """Product images with ordering support."""

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="images",
        help_text="Associated product",
    )
    image = models.ImageField(upload_to=product_image_path, help_text="Product image")
    is_primary = models.BooleanField(
        default=False, help_text="Whether this is the primary product image"
    )
    sort_order = models.PositiveIntegerField(
        default=0, help_text="Display order of images"
    )

    class Meta:
        ordering = ["product", "sort_order", "created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["product"],
                condition=models.Q(is_primary=True),
                name="unique_primary_image_per_product",
            )
        ]

    def __str__(self) -> str:
        return f"{self.product.name} - Image {self.sort_order}"

    def save(self, *args: Any, **kwargs: Any) -> None:
        """Keep exactly one primary image per product that has images."""
        with transaction.atomic():
            Product.objects.select_for_update().get(pk=self.product_id)
            others = ProductImage.objects.filter(product_id=self.product_id).exclude(
                pk=self.pk
            )
            if self.is_primary:
                others.filter(is_primary=True).update(is_primary=False)
            elif not others.filter(is_primary=True).exists():
                self.is_primary = True
            super().save(*args, **kwargs)

    def delete(self, *args: Any, **kwargs: Any) -> tuple[int, dict[str, int]]:
        """Delete the image and promote the next one if it was the primary."""
        with transaction.atomic():
            Product.objects.select_for_update().get(pk=self.product_id)
            result = super().delete(*args, **kwargs)
            remaining = ProductImage.objects.filter(product_id=self.product_id)
            if not remaining.filter(is_primary=True).exists():
                following = remaining.order_by("sort_order", "created_at").first()
                if following is not None:
                    ProductImage.objects.filter(pk=following.pk).update(is_primary=True)
        return result


@receiver(post_delete, sender=ProductImage)
def delete_stored_file(
    sender: type[ProductImage], instance: ProductImage, **kwargs: Any
) -> None:
    """Remove the stored object once the row is really gone."""
    if instance.image.name:
        storage, name = instance.image.storage, instance.image.name
        run_after_commit(lambda: storage.delete(name))
