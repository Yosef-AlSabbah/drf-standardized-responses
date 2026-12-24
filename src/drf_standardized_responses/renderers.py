"""Wrap whatever a view returns in the standard format."""

from collections.abc import Mapping
from typing import Any

from rest_framework import renderers

from drf_standardized_responses.codes import VALIDATION_ERROR, codes_in
from drf_standardized_responses.conf import ResponseConfig, config_for
from drf_standardized_responses.request_id import get_request_id
from drf_standardized_responses.responses import (
    Envelope,
    ProblemDetails,
    error_body,
    success_body,
)

# Statuses that RFC 9110 forbids from carrying content, besides all of 1xx.
_BODYLESS_STATUSES = frozenset({204, 205, 304})


def has_no_body(status_code: int) -> bool:
    """
    Tell whether HTTP forbids a body with this status.

    Args:
        status_code: The HTTP status code.

    Returns:
        ``True`` for 1xx, 204, 205 and 304.
    """
    return status_code < 200 or status_code in _BODYLESS_STATUSES


class StandardResponseRenderer(renderers.JSONRenderer):
    """
    A JSON renderer that puts every response in the standard format.

    - Data with a status below 400 becomes a success body.
    - Data with a status of 400 or more becomes an error body.
    - A body built by `StandardResponse` is not wrapped again. Neither is a dict that
      has both ``success`` and ``message``, unless ``STRICT_ENVELOPE_DETECTION`` is on.
    - A status that must not have a body, such as 204, gets none.
    - A view that opted out gets plain JSON, exactly as from DRF's ``JSONRenderer``.

    Example:
        ::

            REST_FRAMEWORK = {
                "DEFAULT_RENDERER_CLASSES": [
                    "drf_standardized_responses.renderers.StandardResponseRenderer",
                ],
            }
    """

    def render(
        self,
        data: Any,
        accepted_media_type: str | None = None,
        renderer_context: Mapping[str, Any] | None = None,
    ) -> bytes:
        """
        Render the data of a response as JSON in the standard format.

        Args:
            data: What the view put in its response. It is not modified.
            accepted_media_type: The media type agreed on with the client.
            renderer_context: DRF's rendering context. The status code comes from
                its ``response``; without one, the response counts as a success.

        Returns:
            The JSON, or empty bytes for a status that must not have a body.
        """
        context = renderer_context or {}
        response = context.get("response")
        config = config_for(context.get("view"), context.get("request"))

        if config.enabled:
            status_code: int = 200 if response is None else response.status_code
            if has_no_body(status_code):
                return b""
            if not _is_finished(data, config):
                data = _wrap(data, status_code, config)
            if config.request_id and isinstance(data, Envelope):
                data = _with_request_id(data, context.get("request"), config)
            if isinstance(data, ProblemDetails) and response is not None:
                response["Content-Type"] = "application/problem+json"

        rendered: bytes = super().render(data, accepted_media_type, renderer_context)
        return rendered


def _is_finished(data: Any, config: ResponseConfig) -> bool:
    if isinstance(data, Envelope):
        return True
    success, message = config.keys["success"], config.keys["message"]
    return (
        not config.strict_envelope_detection
        and success is not None
        and message is not None
        and isinstance(data, dict)
        and success in data
        and message in data
    )


def _with_request_id(body: Envelope, request: Any, config: ResponseConfig) -> Envelope:
    if request is None:
        return body
    request_id = get_request_id(request)
    if isinstance(body, ProblemDetails):
        return ProblemDetails(body, request_id=request_id)
    # Copy both levels, because the view may still hold them.
    key = str(config.keys["meta"])
    meta = {**(body.get(key) or {}), "request_id": request_id}
    return Envelope({**body, key: meta})


def _wrap(data: Any, status_code: int, config: ResponseConfig) -> Envelope:
    if status_code < 400:
        return success_body(config, data)
    if isinstance(data, dict):
        # Copy, because this dict still belongs to the view.
        errors = dict(data)
        given: dict[str, Any] = {}
        if "message" in errors:
            given["message"] = errors.pop("message")
            # Only for those who asked for codes: others have it in "errors".
            if config.wants_codes and isinstance(errors.get("code"), str):
                given["code"] = errors.pop("code")
        given.setdefault("code", _validation_code(errors, status_code, config))
        return error_body(config, errors=errors, status_code=status_code, **given)
    if isinstance(data, (list, tuple)):
        code = _validation_code(data, status_code, config)
        return error_body(config, errors=data, status_code=status_code, code=code)
    if data:
        return error_body(config, str(data), status_code=status_code)
    return error_body(config, status_code=status_code)


def _validation_code(
    errors: Any, status_code: int, config: ResponseConfig
) -> str | None:
    """Give returned ``serializer.errors`` the same code as raised ones."""
    if status_code == 400 and errors and config.wants_codes and codes_in(errors):
        return VALIDATION_ERROR
    return None
