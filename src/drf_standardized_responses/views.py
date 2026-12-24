"""
Error views for requests that never reach a DRF view.

An unknown URL, for example, is answered by Django, normally with an HTML page.
These views answer in the standard format instead. Name them in the root URLconf.

They follow the ``ENABLED`` and ``SELECTOR`` settings, so a project that also has HTML
pages can keep Django's error pages there. The selector is called with ``None`` for the
view.

Example:
    ::

        # urls.py
        handler400 = "drf_standardized_responses.views.bad_request"
        handler403 = "drf_standardized_responses.views.permission_denied"
        handler404 = "drf_standardized_responses.views.page_not_found"
        handler500 = "drf_standardized_responses.views.server_error"
"""

from collections.abc import Callable

from django.http import HttpRequest, HttpResponse
from django.utils.functional import Promise
from django.views import defaults
from rest_framework import exceptions
from rest_framework.response import Response

from drf_standardized_responses.conf import ResponseConfig, config_for
from drf_standardized_responses.renderers import StandardResponseRenderer
from drf_standardized_responses.responses import error_body


def _respond(
    request: HttpRequest,
    status_code: int,
    message: Callable[[ResponseConfig], str | Promise],
    fallback: Callable[[], HttpResponse],
) -> HttpResponse:
    config = config_for(None, request)
    if not config.enabled:
        return fallback()

    response = Response(
        error_body(config, message(config), status_code=status_code),
        status=status_code,
    )
    renderer = StandardResponseRenderer()
    response.accepted_renderer = renderer
    response.accepted_media_type = renderer.media_type
    # DRF's own APIView sets this attribute from outside as well.
    response.renderer_context = {"request": request}  # type: ignore[attr-defined]
    response.render()
    return response


def bad_request(request: HttpRequest, exception: Exception) -> HttpResponse:
    """
    Answer a request that Django refused, for example for a wrong ``Host``.

    Args:
        request: The request.
        exception: The reason. It is not sent to the client.

    Returns:
        A 400 response.
    """
    return _respond(
        request,
        400,
        lambda config: config.message("request_failed"),
        lambda: defaults.bad_request(request, exception),
    )


def permission_denied(request: HttpRequest, exception: Exception) -> HttpResponse:
    """
    Answer a ``PermissionDenied`` raised outside DRF.

    Args:
        request: The request.
        exception: The exception. Its text is not sent to the client.

    Returns:
        A 403 response.
    """
    return _respond(
        request,
        403,
        lambda _config: str(exceptions.PermissionDenied.default_detail),
        lambda: defaults.permission_denied(request, exception),
    )


def page_not_found(request: HttpRequest, exception: Exception) -> HttpResponse:
    """
    Answer a URL that matches no pattern.

    Args:
        request: The request.
        exception: The exception. It lists the URL patterns, so it is not sent to
            the client.

    Returns:
        A 404 response.
    """
    return _respond(
        request,
        404,
        lambda _config: str(exceptions.NotFound.default_detail),
        lambda: defaults.page_not_found(request, exception),
    )


def server_error(request: HttpRequest) -> HttpResponse:
    """
    Answer an exception that no view handled.

    Django has already logged it and told error trackers.

    Args:
        request: The request.

    Returns:
        A 500 response.
    """
    return _respond(
        request,
        500,
        lambda config: config.message("server_error"),
        lambda: defaults.server_error(request),
    )
