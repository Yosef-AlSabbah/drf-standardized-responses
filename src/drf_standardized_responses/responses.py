"""Build responses in the standard format."""

from enum import Enum
from typing import Any

from django.utils.functional import Promise
from rest_framework.response import Response

from drf_standardized_responses.conf import ResponseConfig, config_for


class _Default(Enum):
    """Tells "not given" from ``None``, which has always been sent as ``null``."""

    DEFAULT = "the message from the settings"


_DEFAULT = _Default.DEFAULT


class Envelope(dict[str, Any]):
    """
    A finished response body.

    It is an ordinary dict. The type tells `StandardResponseRenderer` not to wrap
    the body again. A copy made with ``dict(body)`` loses that mark.
    """


def success_body(
    config: ResponseConfig,
    data: Any = None,
    message: str | Promise | _Default | None = _DEFAULT,
    meta: dict[str, Any] | None = None,
) -> Envelope:
    """
    Build the body of a success response.

    Args:
        config: The settings to use.
        data: The payload. ``None`` becomes the ``EMPTY_DATA`` setting.
        message: A sentence for people.
        meta: Information about the payload. Left out when empty.

    Returns:
        The body.
    """
    keys = config.keys
    body = Envelope()
    if keys["success"] is not None:
        body[keys["success"]] = True
    if keys["message"] is not None:
        body[keys["message"]] = (
            config.message("success") if message is _DEFAULT else message
        )
    body[str(keys["data"])] = data if data is not None else config.new_empty_data()
    if meta:
        body[str(keys["meta"])] = meta
    return body


def error_body(
    config: ResponseConfig,
    message: str | Promise | _Default | None = _DEFAULT,
    errors: Any = None,
) -> Envelope:
    """
    Build the body of an error response.

    Args:
        config: The settings to use.
        message: A sentence for people.
        errors: Details about the error. Left out when empty.

    Returns:
        The body.
    """
    keys = config.keys
    body = Envelope()
    if keys["success"] is not None:
        body[keys["success"]] = False
    if keys["message"] is not None:
        body[keys["message"]] = (
            config.message("error") if message is _DEFAULT else message
        )
    if config.data_in_errors:
        body[str(keys["data"])] = config.new_empty_data()
    if errors:
        body[str(keys["errors"])] = errors
    return body


class StandardResponse:
    """
    Create success and error responses in the standard format.

    Views do not have to use this class: `StandardResponseRenderer` wraps whatever
    they return. Use it to set the message or to add ``meta``.

    Example:
        ::

            def post(self, request):
                order = create_order(request.data)
                return StandardResponse.success(
                    data=OrderSerializer(order).data,
                    message="Order placed",
                    status_code=201,
                )
    """

    @staticmethod
    def success(
        data: Any = None,
        message: str | Promise | _Default = _DEFAULT,
        meta: dict[str, Any] | None = None,
        status_code: int = 200,
        *,
        view: Any = None,
    ) -> Response:
        """
        Create a success response.

        Args:
            data: The payload. ``None`` is sent as the ``EMPTY_DATA`` setting,
                which is ``{}`` unless changed.
            message: A sentence for people. Clients should not depend on it. The
                default is ``MESSAGES["success"]``.
            meta: Information about the payload, such as pagination. The key is
                left out of the body when this is empty.
            status_code: The HTTP status code.
            view: The view, if it overrides settings for itself. Usually ``self``.

        Returns:
            A DRF response whose data is the finished body.
        """
        config = config_for(view, getattr(view, "request", None))
        return Response(success_body(config, data, message, meta), status=status_code)

    @staticmethod
    def error(
        message: str | Promise | _Default = _DEFAULT,
        errors: dict[str, Any] | list[Any] | None = None,
        status_code: int = 400,
        *,
        view: Any = None,
    ) -> Response:
        """
        Create an error response.

        Args:
            message: A sentence for people. Clients should not depend on it. The
                default is ``MESSAGES["error"]``.
            errors: Details, usually a mapping of field name to a list of
                messages. The key is left out of the body when this is empty.
            status_code: The HTTP status code.
            view: The view, if it overrides settings for itself. Usually ``self``.

        Returns:
            A DRF response whose data is the finished body.
        """
        config = config_for(view, getattr(view, "request", None))
        return Response(error_body(config, message, errors), status=status_code)
