"""Pagination that reports its position under ``meta.pagination``."""

from typing import Any

from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response

from drf_standardized_responses.responses import StandardResponse


class StandardPagination(PageNumberPagination):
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

    def get_paginated_response(self, data: Any) -> Response:
        """
        Build the response for one page.

        Args:
            data: The serialized items of the page.

        Returns:
            A success response with the position under ``meta.pagination``.
        """
        # DRF calls paginate_queryset first, which sets both.
        assert self.page is not None
        assert self.request is not None
        return StandardResponse.success(
            data=data,
            meta={
                "pagination": {
                    "next": self.get_next_link(),
                    "previous": self.get_previous_link(),
                    "count": self.page.paginator.count,
                    "current_page": self.page.number,
                    "total_pages": self.page.paginator.num_pages,
                    "page_size": self.get_page_size(self.request),
                }
            },
        )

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
        return data["data"]
