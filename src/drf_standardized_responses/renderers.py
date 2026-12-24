"""
Renderers for standardizing DRF API responses.

This module provides renderers that automatically format API responses
according to the StandardResponse structure.
"""
from rest_framework import renderers

from drf_standardized_responses.responses import StandardResponse


# Statuses that RFC 9110 forbids from carrying content, besides all of 1xx.
_BODYLESS_STATUSES = frozenset({204, 205, 304})


class StandardResponseRenderer(renderers.JSONRenderer):
    """
    Custom renderer that formats all API responses using a standardized structure.

    This renderer ensures that all responses (both success and error) conform to the
    `StandardResponse` format, providing consistency across the API without requiring
    explicit wrapping in views.

    Features:
    - Automatically wraps successful responses in the `StandardResponse.success` format
    - Automatically wraps error responses in the `StandardResponse.error` format
    - Prevents double-wrapping of already formatted responses
    - Sends no body with statuses that must not have one, such as 204

    Usage:
        # In your settings.py
        REST_FRAMEWORK = {
            'DEFAULT_RENDERER_CLASSES': [
                'drf_standardized_responses.renderers.StandardResponseRenderer',
                ...
            ],
        }
    """

    def render(self, data, accepted_media_type=None, renderer_context=None):
        """
        Render the response data into the standardized API response format.

        Args:
            data (Any): The data to be rendered in the response.
            accepted_media_type (str, optional): The accepted media type for the response.
            renderer_context (dict, optional): Additional context for rendering, including the response object.

        Returns:
            bytes: The rendered response in JSON format, or empty bytes for a
                status that must not have a body.
        """
        # Extract the response object from the renderer context
        response = renderer_context.get('response', None) if renderer_context else None

        if response is not None and (
            response.status_code < 200 or response.status_code in _BODYLESS_STATUSES
        ):
            return b''

        # If data already has the expected format structure, assume it's already been wrapped
        if isinstance(data, dict) and "success" in data and "message" in data:
            return super().render(data, accepted_media_type, renderer_context)

        # Handle error responses (status codes >= 400)
        if response and response.status_code >= 400:
            if isinstance(data, dict):
                # Copy, because this dict still belongs to the view
                errors = dict(data)
                message = errors.pop('message', 'An error occurred')
            elif isinstance(data, (list, tuple)):
                message = 'An error occurred'
                errors = data
            else:
                message = str(data) if data else 'An error occurred'
                errors = None

            return super().render(
                StandardResponse.error(
                    message=message,
                    status_code=response.status_code,
                    errors=errors
                ).data,
                accepted_media_type,
                renderer_context
            )

        # Handle success responses (status codes < 400)
        return super().render(
            StandardResponse.success(data=data).data,
            accepted_media_type,
            renderer_context
        )
