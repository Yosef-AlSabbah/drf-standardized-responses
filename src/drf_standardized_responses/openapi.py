"""
Document the standard format with drf-spectacular.

drf-spectacular describes what a serializer returns. It does not know that the renderer
wraps it, so its schema would not match the real responses. `StandardAutoSchema`
corrects that. Install it with
``pip install drf-standardized-responses[spectacular]``.

Example:
    ::

        REST_FRAMEWORK = {
            "DEFAULT_SCHEMA_CLASS": (
                "drf_standardized_responses.openapi.StandardAutoSchema"
            ),
        }
"""

import copy
from typing import Any

from django.http import HttpRequest
from drf_spectacular.openapi import AutoSchema
from drf_spectacular.plumbing import ResolvedComponent
from rest_framework.authentication import BaseAuthentication
from rest_framework.permissions import AllowAny

from drf_standardized_responses.conf import ResponseConfig, config_for, get_config
from drf_standardized_responses.pagination import StandardPaginationMixin
from drf_standardized_responses.renderers import (
    StandardResponseRenderer,
    has_no_body,
)
from drf_standardized_responses.responses import success_body
from drf_standardized_responses.schemas import error_schema, success_schema

#: Descriptions of the errors that `StandardAutoSchema` adds by itself.
ERROR_DESCRIPTIONS = {
    "400": "The input is not valid.",
    "401": "The request has no valid credentials.",
    "403": "The client may not do this.",
    "404": "There is no such object.",
}


class StandardAutoSchema(AutoSchema):
    """
    Describe responses as `StandardResponseRenderer` sends them.

    - Successful responses are described inside the body.
    - An error response declared with ``@extend_schema`` is described as an error
      body, with your serializer as the schema of ``errors``.
    - The errors a view can be expected to give are added, unless you declare them:
      400 where there is input, 401 and 403 where the view asks for credentials or
      permission, and 404 where the URL has a parameter. Override
      `get_error_statuses` to change this.

    The settings apply as they do to real responses, including those of a view and
    of the ``SELECTOR``. The selector gets a request that has only a path and a
    method.
    """

    # Whether the response described last is a page, which the paginator has already
    # put in the standard format.
    _is_page = False

    def get_error_statuses(self) -> list[str]:
        """
        Return the error statuses to add to this operation.

        Returns:
            Statuses as text. Each needs an entry in ``ERROR_DESCRIPTIONS`` to have
            a description.
        """
        statuses = []
        if self.method in ("POST", "PUT", "PATCH"):
            statuses.append("400")
        permissions = self.view.get_permissions()
        if any(not isinstance(permission, AllowAny) for permission in permissions):
            authenticators = self.view.get_authenticators()
            # As in DRF, the first class decides whether a 401 is possible.
            if authenticators and (
                type(authenticators[0]).authenticate_header
                is not BaseAuthentication.authenticate_header
            ):
                statuses.append("401")
            statuses.append("403")
        if "{" in self.path:
            statuses.append("404")
        return statuses

    def _response_config(self) -> ResponseConfig:
        request = HttpRequest()
        request.method = self.method
        request.path = request.path_info = self.path
        return config_for(self.view, request)

    def _standard_media_types(self) -> set[str]:
        return {
            str(renderer.media_type)
            for renderer in self.view.get_renderers()
            if isinstance(renderer, StandardResponseRenderer)
        }

    def _get_paginator(self) -> Any:
        paginator = super()._get_paginator()
        if isinstance(paginator, StandardPaginationMixin):
            paginator.schema_config = self._response_config()
            describe = paginator.get_paginated_response_schema

            def describe_page(schema: Any) -> dict[str, Any]:
                self._is_page = True
                return describe(schema)

            paginator.get_paginated_response_schema = describe_page  # type: ignore[method-assign]
        return paginator

    def get_paginated_name(self, serializer_name: str) -> str:
        """
        Name the component for a page of items.

        Args:
            serializer_name: The name of the item's component.

        Returns:
            A name that differs between pagination styles, and for a view whose
            settings differ from the project's. drf-spectacular uses one name for
            all, so the first page it meets would describe the others too.
        """
        name = str(super().get_paginated_name(serializer_name))
        paginator = self._get_paginator()
        if isinstance(paginator, StandardPaginationMixin):
            name = (paginator.schema_name or type(paginator).__name__) + name
        if self._response_config() != get_config():
            name += f"In{type(self.view).__name__}"
        return name

    def _get_response_bodies(self, direction: Any = "response") -> Any:
        responses = super()._get_response_bodies(direction)
        config = self._response_config()
        media_types = self._standard_media_types()
        if direction != "response" or not config.enabled or not media_types:
            return responses
        for status in self.get_error_statuses():
            if status not in responses:
                responses[status] = self._error_response(
                    config,
                    media_types,
                    {"description": ERROR_DESCRIPTIONS.get(status, "")},
                )
        return dict(sorted(responses.items()))

    def _get_response_for_code(
        self,
        serializer: Any,
        status_code: str,
        media_types: Any = None,
        direction: Any = "response",
    ) -> Any:
        self._is_page = False
        response = super()._get_response_for_code(
            serializer, status_code, media_types, direction
        )
        config = self._response_config()
        ours = self._standard_media_types()
        if (
            direction != "response"
            or not config.enabled
            or not ours
            or not status_code.isdigit()
            or has_no_body(int(status_code))
        ):
            return response

        if int(status_code) >= 400:
            return self._error_response(config, ours, response)

        if self._is_page:
            return response

        content = response.setdefault("content", {})
        if not content:
            # The renderer sends a body even if the view returns nothing.
            response["description"] = ""
            content.update(
                {name: {"schema": {"type": "object"}} for name in sorted(ours)}
            )
        for media_type in ours & set(content):
            content[media_type] = _wrap_success(config, content[media_type])
        return response

    def _error_response(
        self, config: ResponseConfig, media_types: set[str], response: Any
    ) -> Any:
        """Turn the description of the details into one of the whole error body."""
        content = response.get("content", {})
        described = next((content[m] for m in sorted(media_types & set(content))), None)
        if described is not None:
            schema = error_schema(config, described["schema"])
        elif config == get_config():
            component = ResolvedComponent(
                name="ProblemDetails"
                if config.error_format == "problem"
                else "ErrorResponse",
                type=ResolvedComponent.SCHEMA,
                object="drf_standardized_responses.error",
                schema=error_schema(config),
            )
            self.registry.register_on_missing(component)
            schema = component.ref
        else:
            schema = error_schema(config)

        if config.error_format == "problem":
            media_types = {"application/problem+json"}
        return {
            **response,
            "content": {name: {"schema": schema} for name in sorted(media_types)},
        }


def _wrap_success(config: ResponseConfig, media: Any) -> Any:
    media = copy.copy(media)
    media["schema"] = success_schema(config, media["schema"])
    if "examples" in media:
        media["examples"] = {
            name: {**example, "value": success_body(config, example["value"])}
            if "value" in example
            else example
            for name, example in media["examples"].items()
        }
    return media
