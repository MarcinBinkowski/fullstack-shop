"""Development only: shows shop notifications in the iOS simulator on this Mac.

Uses nothing but the standard library. Start it with `make up`.
"""

import hmac
import json
import logging
import os
import subprocess
import tempfile
from collections import OrderedDict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Lock

HOST = os.environ.get("HOST", "127.0.0.1")
PORT = int(os.environ.get("PORT", "5055"))
TOKEN = os.environ.get("SIMULATOR_PUSH_RELAY_TOKEN", "")
BUNDLE_ID = os.environ.get("BUNDLE_ID", "com.anonymous.ReactNativeShop")
DEVICE_ID = os.environ.get("DEVICE_ID", "booted")
MAX_BODY_BYTES = 16_384
REMEMBERED_IDS = 1000
PUSH_TIMEOUT_SECONDS = 15

logger = logging.getLogger("notify")
delivered: OrderedDict[str, None] = OrderedDict()
delivery_lock = Lock()


def push_to_simulator(title: str, body: str) -> None:
    payload = {"aps": {"alert": {"title": title, "body": body}, "sound": "default"}}
    with tempfile.NamedTemporaryFile("w", suffix=".apns") as file:
        json.dump(payload, file)
        file.flush()
        subprocess.run(  # noqa: S603 - fixed program, no shell involved
            ["/usr/bin/xcrun", "simctl", "push", DEVICE_ID, BUNDLE_ID, file.name],
            check=True,
            capture_output=True,
            timeout=PUSH_TIMEOUT_SECONDS,
        )


def deliver_once(notification_id: str, title: str, body: str) -> bool:
    """Deliver a notification unless it was delivered before."""
    with delivery_lock:
        if notification_id and notification_id in delivered:
            return False
        push_to_simulator(title, body)
        if notification_id:
            delivered[notification_id] = None
            if len(delivered) > REMEMBERED_IDS:
                delivered.popitem(last=False)
    return True


class RelayHandler(BaseHTTPRequestHandler):
    timeout = 10

    def respond(self, status: int, message: str) -> None:
        content = json.dumps({"message": message}).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def do_POST(self) -> None:
        if self.path != "/notify":
            return self.respond(404, "Not found")
        given = self.headers.get("X-Relay-Token", "")
        if not hmac.compare_digest(given.encode(), TOKEN.encode()):
            return self.respond(401, "Wrong token")
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= MAX_BODY_BYTES:
                return self.respond(413, "Body is empty or too large")
            message = json.loads(self.rfile.read(length))
            title, body = str(message["title"]), str(message["body"])
            notification_id = str(message.get("data", {}).get("notification_uuid", ""))
        except (ValueError, KeyError, TypeError, AttributeError):
            return self.respond(400, "Invalid message")
        try:
            is_new = deliver_once(notification_id, title, body)
        except (subprocess.SubprocessError, OSError) as exc:
            logger.error("Simulator refused the notification: %s", exc)
            return self.respond(502, "The simulator did not accept the notification")
        return self.respond(200, "Delivered" if is_new else "Already delivered")


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    if not TOKEN:
        raise SystemExit("Set SIMULATOR_PUSH_RELAY_TOKEN, or use `make up`.")
    logger.info("Relay for %s listens on %s:%s", BUNDLE_ID, HOST, PORT)
    ThreadingHTTPServer((HOST, PORT), RelayHandler).serve_forever()


if __name__ == "__main__":
    main()
