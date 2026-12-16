from importlib import import_module

from django.apps import AppConfig


class ProfileConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.profile"

    def ready(self) -> None:
        # Models can only be imported after every app is loaded.
        import_module("apps.profile.signals")
