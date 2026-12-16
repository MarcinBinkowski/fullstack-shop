from allauth.headless.contrib.rest_framework.authentication import (
    XSessionTokenAuthentication,
)


class SessionTokenAuthentication(XSessionTokenAuthentication):
    """Mobile session tokens. Expired or revoked tokens are answered with 401."""

    allow_anonymous_users = False
    allow_invalid_session_tokens = False
