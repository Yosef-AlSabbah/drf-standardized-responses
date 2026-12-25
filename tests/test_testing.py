"""Tests for the assertion helpers."""

import pytest
from django.http import HttpResponse, JsonResponse
from django.test import override_settings
from django.urls import path
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.generics import GenericAPIView
from rest_framework.response import Response
from rest_framework.test import APIClient

from drf_standardized_responses.pagination import StandardPagination
from drf_standardized_responses.testing import (
    assert_error,
    assert_paginated,
    assert_success,
)


class CaseView(GenericAPIView):
    pagination_class = StandardPagination

    def get(self, request, case):
        if case == "invalid":
            raise ValidationError({"name": ["Bad."], "age": ["Bad."]})
        if case == "missing":
            raise NotFound
        if case == "gone":
            return Response(status=204)
        if case == "page":
            return self.get_paginated_response(self.paginate_queryset(range(12)))
        return Response({"id": 1})


class RenamedView(CaseView):
    standard_responses = {"KEYS": {"success": None, "data": "result"}}


urlpatterns = [
    path("html/", lambda request: HttpResponse("<p>" + "x" * 2000)),
    path("flagless/", lambda request: JsonResponse({"data": 1})),
    path("dataless/", lambda request: JsonResponse({"success": True})),
    path("renamed/<case>/", RenamedView.as_view()),
    path("<case>/", CaseView.as_view()),
]
pytestmark = pytest.mark.urls(__name__)

CODES = {"ERROR_CODES": True}
PROBLEM = {"ERROR_FORMAT": "problem"}


def get(case):
    return APIClient().get(f"/{case}/")


def test_success():
    assert assert_success(get("ok")) == {"id": 1}
    assert assert_success(get("ok"), status=200) == {"id": 1}
    assert assert_success(get("renamed/ok")) == {"id": 1}


def test_paginated():
    assert assert_paginated(get("page"), count=12, length=10) == list(range(10))
    assert len(assert_paginated(get("renamed/page"))) == 10


@pytest.mark.parametrize("values", [CODES, PROBLEM])
def test_error(values):
    with override_settings(DRF_STANDARDIZED_RESPONSES=values):
        body = assert_error(
            get("invalid"),
            status=400,
            code="validation_error",
            fields=["age", "name"],
        )
        assert body["errors"]["name"] == ["Bad."]
        assert_error(get("missing"), code="not_found", fields=[])


@pytest.mark.parametrize(
    ("check", "case", "arguments", "message"),
    [
        (assert_success, "missing", {}, "Expected a success, got 404: .*Not found"),
        (assert_success, "ok", {"status": 201}, "Expected status 201, got 200"),
        (assert_success, "html", {}, r"Expected a JSON object, got 200: .*\.\.\.$"),
        (assert_success, "gone", {}, "no body"),
        (assert_success, "flagless", {}, "Expected 'success' to be True"),
        (assert_success, "dataless", {}, "no data"),
        (assert_error, "ok", {}, "Expected an error, got 200"),
        (assert_error, "missing", {"code": "gone"}, "code 'gone', got None"),
        (assert_error, "invalid", {"fields": ["name"]}, r"got \['age', 'name'\]"),
        (assert_paginated, "ok", {}, "no pagination"),
        (assert_paginated, "page", {"count": 3}, "count of 3, got 12"),
        (assert_paginated, "page", {"length": 3}, "3 items on the page, got 10"),
    ],
)
def test_failures_are_explained(check, case, arguments, message):
    with pytest.raises(AssertionError, match=message):
        check(get(case), **arguments)


def test_problem_details_are_required_when_configured():
    response = get("missing")
    with (
        override_settings(DRF_STANDARDIZED_RESPONSES=PROBLEM),
        pytest.raises(AssertionError, match="Not problem details"),
    ):
        assert_error(response)
