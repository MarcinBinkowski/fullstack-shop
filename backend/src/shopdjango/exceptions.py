from typing import Any

from django.db.models import ProtectedError
from rest_framework import status
from rest_framework.exceptions import APIException
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler


class BusinessError(APIException):
    """An expected failure that the client can act on.

    The response always has `error` (text for people) and `code` (for programs).
    """

    status_code: int = status.HTTP_422_UNPROCESSABLE_ENTITY
    default_detail = "The request could not be completed."
    default_code = "business_error"

    def __init__(
        self,
        detail: str | None = None,
        code: str | None = None,
        status_code: int | None = None,
        **extra: Any,
    ) -> None:
        super().__init__(detail, code)
        self.message = detail or self.default_detail
        self.error_code = code or self.default_code
        self.extra = extra
        if status_code is not None:
            self.status_code = status_code


def exception_handler(exc: Exception, context: dict[str, Any]) -> Response | None:
    if isinstance(exc, BusinessError):
        return Response(
            {
                "error": exc.message,
                "detail": exc.message,
                "code": exc.error_code,
                **exc.extra,
            },
            status=exc.status_code,
        )
    if isinstance(exc, ProtectedError):
        message = "Cannot delete this item because other records use it."
        return Response(
            {"error": message, "detail": message, "code": "in_use"},
            status=status.HTTP_409_CONFLICT,
        )
    return drf_exception_handler(exc, context)
