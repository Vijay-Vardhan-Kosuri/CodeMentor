"""Custom DRF exception handler returning structured error payloads."""
from typing import Any

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler


def custom_exception_handler(exc: Exception, context: dict[str, Any]) -> Response | None:
    """Wrap DRF exceptions in a consistent JSON envelope."""
    response = exception_handler(exc, context)
    if response is not None:
        detail = response.data
        if isinstance(detail, dict) and "detail" in detail and len(detail) == 1:
            message = str(detail["detail"])
            errors = None
        elif isinstance(detail, list):
            message = str(detail[0]) if detail else "Request error."
            errors = detail
        else:
            message = "Validation or request error."
            errors = detail

        response.data = {
            "success": False,
            "status_code": response.status_code,
            "message": message,
            "errors": errors,
        }
        return response

    return Response(
        {
            "success": False,
            "status_code": status.HTTP_500_INTERNAL_SERVER_ERROR,
            "message": "An unexpected internal server error occurred.",
            "errors": None,
        },
        status=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )
