"""Pagination that reports its position under ``meta.pagination``."""

from typing import TYPE_CHECKING, Any

from rest_framework.pagination import (
    BasePagination,
    CursorPagination,
    LimitOffsetPagination,
    PageNumberPagination,
)
from rest_framework.response import Response

from drf_standardized_responses.conf import ResponseConfig, config_for
from drf_standardized_responses.responses import success_body
from drf_standardized_responses.schemas import Schema, success_schema

# drf-spectacular needs an example for each member to show a whole page.
_LINK: Schema = {
    "type": "string",
    "format": "uri",
    "nullable": True,
    "example": "https://api.example.com/items/?next-or-previous-page",
}


def _integer(minimum: int, example: int) -> Schema:
    return {"type": "integer", "minimum": minimum, "example": example}


if TYPE_CHECKING:
    _Base = BasePagination
else:
    _Base = object


class StandardPaginationMixin(_Base):
    """
    Put any DRF pagination class in the standard format.

    Combine it with the class and say what goes under ``meta.pagination``.

    Example:
        ::

            class CountlessPagination(StandardPaginationMixin, MyPagination):
                def get_pagination_meta(self):
                    return {"next": self.get_next_link()}

                def get_pagination_schema(self):
                    return {"next": {"type": "string", "nullable": True}}
    """

    #: Set by schema generators, which have a view but no request.
    schema_config: ResponseConfig | None = None

    #: Starts the name of the OpenAPI component for a page. Classes that report
    #: different members need different names. The default is the class name.
    schema_name: str | None = None

    def get_pagination_meta(self) -> dict[str, Any]:
        """
        Return the content of ``meta.pagination`` for the current page.

        Returns:
            A dict that JSON can represent.

        Raises:
            NotImplementedError: If the subclass does not define it.
        """
        raise NotImplementedError

    def get_pagination_schema(self) -> dict[str, Schema]:
        """
        Return the OpenAPI schema of each member of `get_pagination_meta`.

        Returns:
            A schema for each key.

        Raises:
            NotImplementedError: If the subclass does not define it.
        """
        raise NotImplementedError

    def get_paginated_response(self, data: Any) -> Response:
        """
        Build the response for one page.

        Args:
            data: The serialized items of the page.

        Returns:
            A success response with the position under ``meta.pagination``. For a
            view that opted out, the response of the DRF class.
        """
        config = self._config()
        if not config.enabled:
            return super().get_paginated_response(data)
        meta = {"pagination": self.get_pagination_meta()}
        return Response(success_body(config, data, meta=meta))

    def get_paginated_response_schema(self, schema: Any) -> dict[str, Any]:
        """
        Describe the body built by `get_paginated_response`.

        Args:
            schema: The schema of the list of items.

        Returns:
            The schema of the whole body.
        """
        config = self._config()
        if not config.enabled:
            return super().get_paginated_response_schema(schema)
        members = self.get_pagination_schema()
        pagination = {
            "type": "object",
            "properties": members,
            "required": list(members),
        }
        return success_schema(config, schema, {"pagination": pagination})

    def get_results(self, data: Any) -> Any:
        """
        Return the items from a paginated body.

        DRF calls this to decide whether the browsable API shows the filter
        controls, and expects the items under ``results`` unless overridden.

        Args:
            data: The body built by `get_paginated_response`.

        Returns:
            The items on the page.

        Raises:
            KeyError: If ``data`` is not a paginated body. DRF expects this.
        """
        config = self._config()
        if not config.enabled:
            return super().get_results(data)
        return data[config.keys["data"]]

    def _config(self) -> ResponseConfig:
        if self.schema_config is not None:
            return self.schema_config
        # The browsable API asks for results on detail views too, where nothing was
        # paginated and there is no request.
        request = getattr(self, "request", None)
        context = getattr(request, "parser_context", None) or {}
        return config_for(context.get("view"), request)


class StandardPagination(StandardPaginationMixin, PageNumberPagination):
    """
    Page-number pagination in the standard format.

    Clients choose a page with ``?page=2`` and may ask for up to 100 items with
    ``?page_size=50``.

    DRF's ``PAGE_SIZE`` setting has no effect on this class. To change the default
    of 10 items, make a subclass.

    Example:
        ::

            class LargePagination(StandardPagination):
                page_size = 50
                max_page_size = 500


            class ProductViewSet(viewsets.ModelViewSet):
                pagination_class = LargePagination
    """

    page_size = 10
    page_size_query_param = "page_size"
    max_page_size = 100
    page_query_param = "page"
    schema_name = "Standard"

    def get_pagination_meta(self) -> dict[str, Any]:
        """
        Describe the current page.

        Returns:
            The links, the total count, and the number and size of the page.
        """
        # DRF calls paginate_queryset first, which sets both.
        assert self.page is not None
        assert self.request is not None
        return {
            "next": self.get_next_link(),
            "previous": self.get_previous_link(),
            "count": self.page.paginator.count,
            "current_page": self.page.number,
            "total_pages": self.page.paginator.num_pages,
            "page_size": self.get_page_size(self.request),
        }

    def get_pagination_schema(self) -> dict[str, Schema]:
        """
        Describe the members of `get_pagination_meta`.

        Returns:
            A schema for each key.
        """
        return {
            "next": _LINK,
            "previous": _LINK,
            "count": _integer(0, 123),
            "current_page": _integer(1, 2),
            "total_pages": _integer(1, 13),
            "page_size": _integer(1, 10),
        }


class StandardLimitOffsetPagination(StandardPaginationMixin, LimitOffsetPagination):
    """
    Limit-offset pagination in the standard format.

    Clients ask for ``?limit=20&offset=40``. The default limit is 10 and the largest
    is 100. DRF's ``PAGE_SIZE`` setting has no effect; make a subclass to change the
    limits.

    Example:
        ::

            class LogPagination(StandardLimitOffsetPagination):
                default_limit = 200
                max_limit = 1000
    """

    default_limit = 10
    max_limit = 100
    schema_name = "StandardLimitOffset"

    def get_pagination_meta(self) -> dict[str, Any]:
        """
        Describe the current page.

        Returns:
            The links, the total count, the limit and the offset.
        """
        return {
            "next": self.get_next_link(),
            "previous": self.get_previous_link(),
            "count": self.count,
            "limit": self.limit,
            "offset": self.offset,
        }

    def get_pagination_schema(self) -> dict[str, Schema]:
        """
        Describe the members of `get_pagination_meta`.

        Returns:
            A schema for each key.
        """
        return {
            "next": _LINK,
            "previous": _LINK,
            "count": _integer(0, 123),
            "limit": _integer(1, 10),
            "offset": _integer(0, 20),
        }


class StandardCursorPagination(StandardPaginationMixin, CursorPagination):
    """
    Cursor pagination in the standard format.

    It suits large tables and lists that grow while someone reads them: it never
    counts the rows, and items do not repeat or go missing between pages. Clients can
    only follow the links.

    As in DRF, items are ordered by ``-created`` unless a subclass or the view's
    ordering filter says otherwise. DRF's ``PAGE_SIZE`` setting has no effect.

    Example:
        ::

            class EventPagination(StandardCursorPagination):
                ordering = "-occurred_at"
                page_size = 50
    """

    page_size = 10
    page_size_query_param = "page_size"
    max_page_size = 100
    schema_name = "StandardCursor"

    def get_pagination_meta(self) -> dict[str, Any]:
        """
        Describe the current page.

        Returns:
            The links and the size of the page.
        """
        return {
            "next": self.get_next_link(),
            "previous": self.get_previous_link(),
            "page_size": self.page_size,
        }

    def get_pagination_schema(self) -> dict[str, Schema]:
        """
        Describe the members of `get_pagination_meta`.

        Returns:
            A schema for each key.
        """
        return {
            "next": _LINK,
            "previous": _LINK,
            "page_size": _integer(1, 10),
        }
