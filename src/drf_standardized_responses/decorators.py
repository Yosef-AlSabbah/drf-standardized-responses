"""Configure function-based views."""

from collections.abc import Callable
from typing import Any, TypeVar

from drf_standardized_responses.conf import Override

_View = TypeVar("_View", bound=Callable[..., Any])


def standard_responses(value: Override) -> Callable[[_View], _View]:
    """
    Set ``standard_responses`` on a view made with DRF's ``@api_view``.

    Put it above ``@api_view``. On a class-based view, set the attribute instead.

    Args:
        value: ``False`` to leave the standard format, ``True`` to use it, or a
            dict of settings to override for this view.

    Returns:
        A decorator that returns the same view.

    Raises:
        TypeError: If the decorated function is not a DRF view.

    Example:
        ::

            @standard_responses(False)
            @api_view(["GET"])
            def health(request):
                return Response({"status": "ok"})
    """

    def decorator(view: _View) -> _View:
        view_class = getattr(view, "cls", None)
        if view_class is None:
            raise TypeError(
                "@standard_responses must be placed above @api_view. "
                "On a class-based view, set the standard_responses attribute."
            )
        view_class.standard_responses = value
        return view

    return decorator
