from typing import Any

import requests
from django.conf import settings


class PushRelayClient:
    """Sends notifications to the iOS simulator relay used in development."""

    @property
    def is_configured(self) -> bool:
        return bool(settings.SIMULATOR_PUSH_RELAY_URL)

    def send(self, title: str, body: str, data: dict[str, Any]) -> None:
        """Deliver one notification. Raises `requests.RequestException` on failure."""
        response = requests.post(
            settings.SIMULATOR_PUSH_RELAY_URL,
            json={"title": title, "body": body, "data": data},
            headers={"X-Relay-Token": settings.SIMULATOR_PUSH_RELAY_TOKEN},
            timeout=5,
        )
        response.raise_for_status()
