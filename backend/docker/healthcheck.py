"""Exit with an error when the web server does not answer."""

import os
import urllib.request

host = os.environ["ALLOWED_HOSTS"].split(",")[0].strip().lstrip(".")
request = urllib.request.Request(
    "http://127.0.0.1:8000/healthz", headers={"Host": host}
)
urllib.request.urlopen(request, timeout=5).close()  # noqa: S310 - fixed local address
