"""
Give each request an id, to find the log lines behind a response.

With ``"REQUEST_ID": True``, every body has the id under ``meta.request_id``. Add
`RequestIDMiddleware` to have it in a response header too, and `RequestIDFilter` to
have it in the logs.

Example:
    ::

        MIDDLEWARE = [
            "drf_standardized_responses.request_id.RequestIDMiddleware",
            # the rest
        ]
        DRF_STANDARDIZED_RESPONSES = {"REQUEST_ID": True}
"""

import logging
import re
import uuid
from collections.abc import Awaitable, Callable
from contextvars import ContextVar
from typing import Any

from asgiref.sync import iscoroutinefunction, markcoroutinefunction
from django.http import HttpRequest
from django.http.response import HttpResponseBase

from drf_standardized_responses.conf import get_config

# The value comes from outside and goes into logs, headers and bodies, so accept only
# what cannot forge a log line or fill a disk.
_SAFE_ID = re.compile(r"[A-Za-z0-9._:/+=-]{1,128}")

_current_id: ContextVar[str | None] = ContextVar("request_id", default=None)


def get_request_id(request: Any) -> str:
    """
    Return the id of a request.

    The id is the first of these:

    1. ``request.request_id``, if something has set it before
    2. the ``X-Request-ID`` header, if it holds up to 128 letters, digits or
       ``. _ : / + = -``
    3. a new random id

    It is kept in ``request.request_id``, so every call gives the same one.

    Args:
        request: A Django or DRF request.

    Returns:
        The id.
    """
    # DRF wraps Django's request; keep the id where both can see it.
    request = getattr(request, "_request", request)
    existing = getattr(request, "request_id", None)
    if existing:
        return str(existing)

    given = request.headers.get(get_config().request_id_header, "")
    request_id = given if _SAFE_ID.fullmatch(given) else uuid.uuid4().hex
    request.request_id = request_id
    return request_id


class RequestIDMiddleware:
    """
    Set ``request.request_id`` and send it back in the ``X-Request-ID`` header.

    Put it first in ``MIDDLEWARE``, so that the id covers the log lines of the other
    middleware. It works with synchronous and asynchronous views. The
    ``REQUEST_ID_HEADER`` setting changes the name of the header.
    """

    sync_capable = True
    async_capable = True

    def __init__(self, get_response: Callable[[HttpRequest], Any]) -> None:
        self.get_response = get_response
        self._is_async = iscoroutinefunction(get_response)
        if self._is_async:
            markcoroutinefunction(self)

    def __call__(
        self, request: HttpRequest
    ) -> HttpResponseBase | Awaitable[HttpResponseBase]:
        """
        Handle a request.

        Args:
            request: The request.

        Returns:
            The response with the header added, or an awaitable of it.
        """
        if self._is_async:
            return self._acall(request)
        request_id = get_request_id(request)
        token = _current_id.set(request_id)
        try:
            return self._finish(self.get_response(request), request_id)
        finally:
            _current_id.reset(token)

    async def _acall(self, request: HttpRequest) -> HttpResponseBase:
        request_id = get_request_id(request)
        token = _current_id.set(request_id)
        try:
            return self._finish(await self.get_response(request), request_id)
        finally:
            _current_id.reset(token)

    @staticmethod
    def _finish(response: HttpResponseBase, request_id: str) -> HttpResponseBase:
        response.headers[get_config().request_id_header] = request_id
        return response


class RequestIDFilter(logging.Filter):
    """
    Add ``request_id`` to log records, for use in a format string.

    It needs `RequestIDMiddleware`. Outside a request the value is ``"-"``.

    Example:
        ::

            LOGGING = {
                "version": 1,
                "filters": {
                    "request_id": {
                        "()": "drf_standardized_responses.request_id.RequestIDFilter"
                    }
                },
                "formatters": {
                    "default": {"format": "%(levelname)s [%(request_id)s] %(message)s"}
                },
                "handlers": {
                    "console": {
                        "class": "logging.StreamHandler",
                        "filters": ["request_id"],
                        "formatter": "default",
                    }
                },
                "root": {"handlers": ["console"]},
            }
    """

    def filter(self, record: logging.LogRecord) -> bool:
        """
        Add the id to a record.

        Args:
            record: The record. It is changed in place.

        Returns:
            Always ``True``, so nothing is filtered out.
        """
        record.request_id = _current_id.get() or "-"
        return True
