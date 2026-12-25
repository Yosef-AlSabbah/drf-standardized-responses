"""Build responses in the standard format."""

from typing import Any

from rest_framework.response import Response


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
        message: str = "Operation successful",
        meta: dict[str, Any] | None = None,
        status_code: int = 200,
    ) -> Response:
        """
        Create a success response.

        Args:
            data: The payload. ``None`` is sent as ``{}``.
            message: A sentence for people. Clients should not depend on it.
            meta: Information about the payload, such as pagination. The key is
                left out of the body when this is empty.
            status_code: The HTTP status code.

        Returns:
            A DRF response whose data is the finished body.
        """
        response_data = {
            "success": True,
            "message": message,
            "data": data if data is not None else {},
        }

        if meta:
            response_data["meta"] = meta

        return Response(response_data, status=status_code)

    @staticmethod
    def error(
        message: str = "An error occurred",
        errors: dict[str, Any] | list[Any] | None = None,
        status_code: int = 400,
    ) -> Response:
        """
        Create an error response.

        Args:
            message: A sentence for people. Clients should not depend on it.
            errors: Details, usually a mapping of field name to a list of
                messages. The key is left out of the body when this is empty.
            status_code: The HTTP status code.

        Returns:
            A DRF response whose data is the finished body.
        """
        response_data: dict[str, Any] = {
            "success": False,
            "message": message,
            "data": {},
        }

        if errors:
            response_data["errors"] = errors

        return Response(response_data, status=status_code)
