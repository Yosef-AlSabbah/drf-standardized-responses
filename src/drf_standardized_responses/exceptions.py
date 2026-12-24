"""Turn exceptions into error responses in the standard format."""

import logging
from typing import Any

from django.core.signals import got_request_exception
from django.http import Http404
from django.utils.functional import Promise
from rest_framework.exceptions import NotFound
from rest_framework.response import Response
from rest_framework.views import exception_handler, set_rollback

from drf_standardized_responses.responses import StandardResponse

logger = logging.getLogger(__name__)


def standardized_exception_handler(exc: Exception, context: dict[str, Any]) -> Response:
    """
    Handle an exception raised by a view.

    Exceptions that DRF handles keep their status and headers, such as
    ``WWW-Authenticate`` and ``Retry-After``; only the body changes.

    Any other exception becomes a generic 500 response that says nothing about the
    cause. Because the exception stops here, this handler does what Django would
    have done with it: it logs the traceback, rolls back the ``ATOMIC_REQUESTS``
    transaction and sends ``got_request_exception``, the signal error trackers
    listen to.

    Args:
        exc: The exception.
        context: DRF's description of where it was raised, with ``view`` and
            ``request``.

    Returns:
        The error response.

    Example:
        ::

            REST_FRAMEWORK = {
                "EXCEPTION_HANDLER": (
                    "drf_standardized_responses.exceptions."
                    "standardized_exception_handler"
                ),
            }
    """
    response = exception_handler(exc, context)

    if response is None:
        _report_unhandled(exc, context)
        return StandardResponse.error(message="Internal server error", status_code=500)

    errors = None
    detail = getattr(exc, "detail", None)

    if isinstance(exc, Http404):
        message = _http404_message(exc)
    elif isinstance(detail, (list, dict)):
        message = (
            "Validation failed" if response.status_code == 400 else "Request failed"
        )
        errors = detail
    else:
        message = str(detail) if detail else "Request failed"

    # Replace the body only, so that the headers DRF set are not lost.
    response.data = StandardResponse.error(
        message=message, errors=errors, status_code=response.status_code
    ).data
    return response


def _http404_message(exc: Http404) -> str:
    """
    Return the text given to ``Http404``, or DRF's "Not found." if there is none.

    ``Http404`` accepts any object. Django's own URL resolver passes a dict that
    lists URL patterns, which is not something to send to a client.
    """
    detail = exc.args[0] if exc.args else None
    if detail and isinstance(detail, (str, Promise)):
        return str(detail)
    return str(NotFound.default_detail)


def _report_unhandled(exc: Exception, context: dict[str, Any]) -> None:
    """Do for a swallowed exception what Django does for one that reaches it."""
    logger.error("Internal server error occurred", exc_info=exc)
    set_rollback()
    # Receivers expect Django's request, not the DRF wrapper around it.
    request = context.get("request")
    got_request_exception.send(
        sender=None, request=getattr(request, "_request", request)
    )
