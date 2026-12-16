from functools import lru_cache
from typing import Any

import boto3
from botocore.config import Config
from django.conf import settings


@lru_cache(maxsize=1)
def _signing_client() -> Any:
    """Client bound to the public media host. Signing makes no network calls."""
    return boto3.client(
        "s3",
        endpoint_url=settings.MEDIA_PUBLIC_ENDPOINT_URL,
        aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
        aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
        region_name=settings.AWS_S3_REGION_NAME,
        config=Config(signature_version="s3v4", s3={"addressing_style": "path"}),
    )


def presign_download(key: str | None, expires: int = 3600) -> str | None:
    """Return a temporary URL for an object, reachable by browsers and phones."""
    if not key:
        return None
    url: str = _signing_client().generate_presigned_url(
        "get_object",
        Params={"Bucket": settings.AWS_STORAGE_BUCKET_NAME, "Key": key},
        ExpiresIn=expires,
    )
    return url
