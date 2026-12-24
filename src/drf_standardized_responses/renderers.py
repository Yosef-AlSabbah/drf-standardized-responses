"""Wrap whatever a view returns in the standard format."""

from collections.abc import Mapping
from typing import Any

from rest_framework import renderers

from drf_standardized_responses.responses import StandardResponse

# Statuses that RFC 9110 forbids from carrying content, besides all of 1xx.
_BODYLESS_STATUSES = frozenset({204, 205, 304})


class StandardResponseRenderer(renderers.JSONRenderer):
    """
    A JSON renderer that puts every response in the standard format.

    - Data with a status below 400 becomes a success body.
    - Data with a status of 400 or more becomes an error body.
    - A dict that has both ``success`` and ``message`` is taken for a finished body
      and is not wrapped again.
    - A status that must not have a body, such as 204, gets none.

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
        response = (renderer_context or {}).get("response")
        status_code: int = 200 if response is None else response.status_code

        if status_code < 200 or status_code in _BODYLESS_STATUSES:
            return b""

        if isinstance(data, dict) and "success" in data and "message" in data:
            body = data
        elif status_code >= 400:
            body = self._error_body(data, status_code)
        else:
            body = StandardResponse.success(data=data).data

        rendered: bytes = super().render(body, accepted_media_type, renderer_context)
        return rendered

    @staticmethod
    def _error_body(data: Any, status_code: int) -> Any:
        message = "An error occurred"
        errors: Any = None

        if isinstance(data, dict):
            # Copy, because this dict still belongs to the view.
            errors = dict(data)
            message = errors.pop("message", message)
        elif isinstance(data, (list, tuple)):
            errors = data
        elif data:
            message = str(data)

        return StandardResponse.error(
            message=message, errors=errors, status_code=status_code
        ).data
