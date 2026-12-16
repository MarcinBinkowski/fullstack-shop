"""Starts the settings in a separate process, as a real deployment does."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

SOURCE = Path(__file__).resolve().parent.parent / "src"
PRODUCTION = {
    "SECRET_KEY": "k" * 30 + "0123456789abcdefghijklmnopqrstuvwxyz",
    "ALLOWED_HOSTS": "shop.example.com",
    "FRONTEND_URL": "https://admin.example.com",
    "POSTGRES_DB": "shop",
    "POSTGRES_USER": "shop",
    "POSTGRES_PASSWORD": "x",
    "POSTGRES_HOST": "db",
    "CACHE_URL": "redis://redis:6379/2",
    "CELERY_BROKER_URL": "redis://redis:6379/0",
    "AWS_ACCESS_KEY_ID": "x",
    "AWS_SECRET_ACCESS_KEY": "x",
    "AWS_STORAGE_BUCKET_NAME": "x",
    "AWS_S3_ENDPOINT_URL": "http://storage:8333",
    "AWS_S3_REGION_NAME": "us-east-1",
    "MEDIA_PUBLIC_ENDPOINT_URL": "https://media.example.com",
    "STRIPE_SECRET_KEY": "sk_live_x",
    "STRIPE_WEBHOOK_SECRET": "whsec_x",
    "TRUSTED_PROXY_COUNT": "1",
}


def manage(
    environment: dict[str, str], *arguments: str
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # noqa: S603 - fixed command without outside input
        [sys.executable, "manage.py", *arguments],
        cwd=SOURCE,
        env={
            **os.environ,
            "DJANGO_SETTINGS_MODULE": "shopdjango.settings",
            "DEBUG": "false",
            **environment,
        },
        capture_output=True,
        text=True,
        timeout=60,
    )


def test_production_settings_pass_the_deployment_check() -> None:
    result = manage(PRODUCTION, "check", "--deploy", "--fail-level", "WARNING")
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("name", sorted(set(PRODUCTION) - {"TRUSTED_PROXY_COUNT"}))
def test_missing_production_value_stops_the_start(name: str) -> None:
    environment = {key: value for key, value in PRODUCTION.items() if key != name}
    result = manage({**environment, name: ""}, "check")
    assert result.returncode != 0
    assert name in result.stderr
