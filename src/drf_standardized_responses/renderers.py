"""Wrap whatever a view returns in the standard format."""

from collections.abc import Mapping
from typing import Any

from rest_framework import renderers

from drf_standardized_responses.conf import ResponseConfig, config_for
from drf_standardized_responses.responses import Envelope, error_body, success_body

# Statuses that RFC 9110 forbids from carrying content, besides all of 1xx.
_BODYLESS_STATUSES = frozenset({204, 205, 304})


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
            if status_code < 200 or status_code in _BODYLESS_STATUSES:
                return b""
            if not _is_finished(data, config):
                data = _wrap(data, status_code, config)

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


def _wrap(data: Any, status_code: int, config: ResponseConfig) -> Envelope:
    if status_code < 400:
        return success_body(config, data)
    if isinstance(data, dict):
        # Copy, because this dict still belongs to the view.
        errors = dict(data)
        if "message" in errors:
            return error_body(config, errors.pop("message"), errors)
        return error_body(config, errors=errors)
    if isinstance(data, (list, tuple)):
        return error_body(config, errors=data)
    if data:
        return error_body(config, str(data))
    return error_body(config)
