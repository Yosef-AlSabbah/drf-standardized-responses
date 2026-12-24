"""
Measure what the package adds to rendering a response.

It renders the same data with DRF's ``JSONRenderer`` and with
``StandardResponseRenderer``, in alternating rounds, and compares the medians. The last
rows compare DRF with itself: they show how much of a difference is only noise.

Run it with::

    uv run python benchmarks/overhead.py
"""

import statistics
import time

import django
from django.conf import settings

settings.configure(USE_TZ=True)
django.setup()

from django.test import override_settings  # noqa: E402
from rest_framework.renderers import JSONRenderer  # noqa: E402
from rest_framework.request import Request  # noqa: E402
from rest_framework.response import Response  # noqa: E402
from rest_framework.test import APIRequestFactory  # noqa: E402
from rest_framework.views import APIView  # noqa: E402

from drf_standardized_responses.renderers import StandardResponseRenderer  # noqa: E402

ROUNDS = 60
SECONDS_PER_ROUND = 0.01

FEATURES = {
    "ERROR_CODES": True,
    "REQUEST_ID": True,
    "KEYS": {"message": "msg"},
}


class OverridingView(APIView):
    """A view that makes the package merge settings on every response."""

    standard_responses = {"KEYS": {"data": "result"}}


def rows(count):
    """Return a typical list of ``count`` objects."""
    return [
        {
            "id": n,
            "name": f"Product {n}",
            "price": "19.90",
            "in_stock": n % 3 > 0,
            "tags": ["new", "sale"],
            "supplier": {"id": n % 50, "country": "PS"},
        }
        for n in range(count)
    ]


def microseconds(renderer, data, view, loops):
    """Return the time of one rendering, averaged over ``loops``."""
    context = {
        "response": Response(data),
        "request": Request(APIRequestFactory().get("/")),
        "view": view,
    }
    start = time.perf_counter()
    for _ in range(loops):
        renderer.render(data, "application/json", context)
    return (time.perf_counter() - start) / loops * 1e6


def compare(data, view, renderer=StandardResponseRenderer):
    """Return the median time of DRF's renderer and of another one."""
    plain, standard = JSONRenderer(), renderer()
    once = microseconds(plain, data, view, 1) / 1e6
    loops = max(1, int(SECONDS_PER_ROUND / once))
    times = {plain: [], standard: []}
    for number in range(ROUNDS):
        # Neither may always go first, since the first warms the cache.
        order = [plain, standard] if number % 2 else [standard, plain]
        for renderer_ in order:
            times[renderer_].append(microseconds(renderer_, data, view, loops))
    return [statistics.median(times[renderer_]) for renderer_ in (plain, standard)]


def main():
    """Print a table."""
    cases = [
        ("default settings", {}, APIView(), StandardResponseRenderer),
        (
            "codes, request id, renamed key",
            FEATURES,
            APIView(),
            StandardResponseRenderer,
        ),
        (
            "a view that overrides settings",
            {},
            OverridingView(),
            StandardResponseRenderer,
        ),
        ("noise (DRF against itself)", {}, APIView(), JSONRenderer),
    ]
    print(f"{'':32}{'items':>7}{'DRF':>12}{'package':>12}{'added':>10}{'':>8}")
    for name, values, view, renderer in cases:
        with override_settings(DRF_STANDARDIZED_RESPONSES=values):
            for count in (1, 100, 10_000):
                plain, standard = compare(rows(count), view, renderer)
                added = standard - plain
                print(
                    f"{name:32}{count:>7}{plain:>9.1f} us{standard:>9.1f} us"
                    f"{added:>7.1f} us{added / plain:>8.1%}"
                )


if __name__ == "__main__":
    main()
