"""
Stable codes that say what went wrong.

A message is for people and may be reworded or translated. A code is for programs
and does not change within a major version.
"""

from collections.abc import Mapping
from types import MappingProxyType
from typing import Any

from django.core.exceptions import BadRequest, PermissionDenied, SuspiciousOperation
from django.http import Http404
from django.http.multipartparser import MultiPartParserError
from rest_framework.exceptions import APIException, ErrorDetail, ValidationError

#: The code of a response whose ``errors`` say which input was wrong.
VALIDATION_ERROR = "validation_error"

#: The code of an unexpected exception.
SERVER_ERROR = "server_error"

#: What Django raises when the request, not the application, is at fault. It answers
#: these with a 400; DRF does not know them.
REFUSED_REQUEST = (BadRequest, MultiPartParserError, SuspiciousOperation)

#: The code of an error status that a view returned without naming a code. Where
#: DRF has an exception for the status, this is the code of that exception.
STATUS_CODES: Mapping[int, str] = MappingProxyType(
    {
        400: "bad_request",
        401: "not_authenticated",
        402: "payment_required",
        403: "permission_denied",
        404: "not_found",
        405: "method_not_allowed",
        406: "not_acceptable",
        409: "conflict",
        410: "gone",
        412: "precondition_failed",
        413: "content_too_large",
        415: "unsupported_media_type",
        422: "unprocessable_content",
        429: "throttled",
        500: SERVER_ERROR,
        502: "bad_gateway",
        503: "service_unavailable",
        504: "gateway_timeout",
    }
)


def code_for_status(status_code: int) -> str:
    """
    Return the code for an error status.

    Args:
        status_code: An HTTP status of 400 or more.

    Returns:
        The code from `STATUS_CODES`, or ``"error"`` for a status not listed there.
    """
    return STATUS_CODES.get(status_code, "error")


def code_for_exception(exc: Exception) -> str:
    """
    Return the code for an exception raised by a view.

    Args:
        exc: Any exception.

    Returns:
        The code given to a DRF exception, or its class's ``default_code``, or
        the code of its status if the class names none;
        ``"validation_error"`` for a ``ValidationError``; ``"bad_request"`` for a
        request that Django refuses; ``"server_error"`` for any other exception.

    Example:
        ::

            >>> code_for_exception(NotFound("No such order", code="no_order"))
            'no_order'
    """
    if isinstance(exc, ValidationError):
        return VALIDATION_ERROR
    if isinstance(exc, APIException):
        code = (
            exc.detail.code if isinstance(exc.detail, ErrorDetail) else exc.default_code
        )
        # A subclass that names no code inherits "error", which says less than the
        # status does.
        if code == APIException.default_code:
            return code_for_status(exc.status_code)
        return str(code)
    if isinstance(exc, Http404):
        return STATUS_CODES[404]
    if isinstance(exc, PermissionDenied):
        return STATUS_CODES[403]
    if isinstance(exc, REFUSED_REQUEST):
        return STATUS_CODES[400]
    return SERVER_ERROR


def codes_in(errors: Any) -> Any:
    """
    Return the codes in a structure of DRF error details.

    Args:
        errors: What ``serializer.errors`` or ``ValidationError.detail`` holds.

    Returns:
        The same structure with each message replaced by its code, or ``None`` if
        any part of it is not a DRF error detail and so has no code.

    Example:
        ::

            >>> codes_in(serializer.errors)
            {'name': ['required']}
    """
    if isinstance(errors, ErrorDetail):
        return errors.code
    if isinstance(errors, dict):
        by_key = {key: codes_in(value) for key, value in errors.items()}
        return None if None in by_key.values() else by_key
    if isinstance(errors, (list, tuple)):
        in_order = [codes_in(value) for value in errors]
        return None if None in in_order else in_order
    return None
