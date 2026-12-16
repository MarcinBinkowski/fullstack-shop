"""Settings for the test suite. Needs only a PostgreSQL server."""

import os

os.environ["DEBUG"] = "true"
os.environ["STRIPE_WEBHOOK_SECRET"] = "whsec_test"

from shopdjango.settings import *  # noqa: E402, F403 - the environment must be set before settings load

CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
