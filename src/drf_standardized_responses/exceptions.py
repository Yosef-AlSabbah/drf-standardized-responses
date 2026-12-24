"""Turn exceptions into error responses in the standard format."""

import asyncio
import logging
from concurrent.futures import ThreadPoolExecutor
from contextvars import copy_context
from typing import Any

from django.conf import settings
from django.core.exceptions import SuspiciousOperation
from django.core.signals import got_request_exception
from django.http import Http404
from django.utils.functional import Promise
from django.utils.log import log_response
from rest_framework.exceptions import NotFound
from rest_framework.response import Response
from rest_framework.views import exception_handler, set_rollback

from drf_standardized_responses.codes import REFUSED_REQUEST, code_for_exception
from drf_standardized_responses.conf import ResponseConfig, config_for
from drf_standardized_responses.responses import error_body

logger = logging.getLogger(__name__)


def standardized_exception_handler(
    exc: Exception, context: dict[str, Any]
) -> Response | None:
    """
    Handle an exception raised by a view.

    Exceptions that DRF handles keep their status and headers, such as
    ``WWW-Authenticate`` and ``Retry-After``; only the body changes.

    A request that Django refuses, for example for its size, gets a 400, as in any
    Django view.

    Any other exception becomes a generic 500 response that says nothing about the
    cause. Because the exception stops here, this handler does what Django would
    have done with it: it logs the traceback, rolls back the ``ATOMIC_REQUESTS``
    transaction and sends ``got_request_exception``, the signal error trackers
    listen to. The ``UNHANDLED_EXCEPTIONS`` setting can let Django have it instead.

    A view that opted out of the standard format gets DRF's own behaviour.

    Args:
        exc: The exception.
        context: DRF's description of where it was raised, with ``view`` and
            ``request``.

    Returns:
        The error response, or ``None`` to have DRF raise the exception again.

    Example:
        ::

            REST_FRAMEWORK = {
                "EXCEPTION_HANDLER": (
                    "drf_standardized_responses.exceptions."
                    "standardized_exception_handler"
                ),
            }
    """
    config = config_for(context.get("view"), context.get("request"))
    response = exception_handler(exc, context)

    if not config.enabled:
        return response

    code = code_for_exception(exc) if config.wants_codes else None

    if response is None:
        if config.unhandled_exceptions == "raise" or (
            config.unhandled_exceptions == "raise_in_debug" and settings.DEBUG
        ):
            return None
        if isinstance(exc, REFUSED_REQUEST):
            body = error_body(config, config.message("request_failed"), None, 400, code)
            response = Response(body, status=400)
            _report_refused(exc, context, response)
            return response
        _report_unhandled(exc, context)
        body = error_body(config, config.message("server_error"), None, 500, code)
        return Response(body, status=500)

    errors = None
    detail = getattr(exc, "detail", None)
    message: str | Promise

    if isinstance(exc, Http404):
        message = _http404_message(exc, config)
    elif isinstance(detail, (list, dict)):
        message = config.message(
            "validation_error" if response.status_code == 400 else "request_failed"
        )
        errors = detail
    else:
        message = str(detail) if detail else config.message("request_failed")

    # Replace the body only, so that the headers DRF set are not lost.
    response.data = error_body(config, message, errors, response.status_code, code)
    return response


def _http404_message(exc: Http404, config: ResponseConfig) -> str:
    """
    Return the text given to ``Http404``, or DRF's "Not found." if there is none.

    ``Http404`` accepts any object. Django's own URL resolver passes a dict that
    lists URL patterns, which is not something to send to a client.
    """
    detail = exc.args[0] if exc.args else None
    if config.expose_http404_message and detail and isinstance(detail, (str, Promise)):
        return str(detail)
    return str(NotFound.default_detail)


def _report_refused(
    exc: Exception, context: dict[str, Any], response: Response
) -> None:
    """Do for a refused request what Django does when the exception reaches it."""
    set_rollback()
    if isinstance(exc, SuspiciousOperation):
        # Security monitoring listens to these loggers. Django itself logs the other
        # refused requests when it sees the 400.
        log_response(
            str(exc),
            response=response,
            request=_django_request(context),
            logger=logging.getLogger(f"django.security.{type(exc).__name__}"),
            level="error",
            exception=exc,
        )


def _django_request(context: dict[str, Any]) -> Any:
    """Return Django's request, not the DRF wrapper around it."""
    request = context.get("request")
    return getattr(request, "_request", request)


def _report_unhandled(exc: Exception, context: dict[str, Any]) -> None:
    """Do for a swallowed exception what Django does for one that reaches it."""
    logger.error("Internal server error occurred", exc_info=exc)
    set_rollback()
    request = _django_request(context)

    if _in_event_loop():
        # An asynchronous receiver cannot be called from a thread that runs an event
        # loop. Django sends the signal from another thread in this case too.
        with ThreadPoolExecutor(max_workers=1) as executor:
            executor.submit(
                copy_context().run, _send_from_thread, exc, request
            ).result()
    else:
        got_request_exception.send(sender=None, request=request)


def _in_event_loop() -> bool:
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return False
    return True


def _send_from_thread(exc: Exception, request: Any) -> None:
    traceback = exc.__traceback__
    try:
        # Receivers read the exception from sys.exc_info(), which is per thread.
        raise exc
    except Exception:
        # Raising added this function to the traceback.
        exc.__traceback__ = traceback
        got_request_exception.send(sender=None, request=request)
