"""Tests for error codes, problem details and the project-wide error views."""

import pytest
from django.core.checks.urls import check_custom_error_handlers
from django.core.exceptions import PermissionDenied, SuspiciousOperation
from django.http import Http404
from django.test import Client, override_settings
from django.urls import path
from rest_framework import serializers
from rest_framework.exceptions import (
    APIException,
    ErrorDetail,
    NotAuthenticated,
    NotFound,
    ValidationError,
)
from rest_framework.response import Response
from rest_framework.test import APIClient
from rest_framework.views import APIView

from drf_standardized_responses.codes import STATUS_CODES, code_for_exception, codes_in
from drf_standardized_responses.responses import StandardResponse


class PersonSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=3)
    age = serializers.IntegerField()


class OutOfStock(APIException):
    status_code = 409
    default_detail = "Out of stock."
    default_code = "out_of_stock"


class NamelessConflict(APIException):
    status_code = 409


def _raise(exc):
    raise exc


def _errors():
    serializer = PersonSerializer(data={"name": "long"})
    serializer.is_valid()
    return serializer.errors


CASES = {
    "raise-validation": lambda: _raise(ValidationError(_errors())),
    "return-validation": lambda: Response(_errors(), status=400),
    "validation-string": lambda: _raise(ValidationError("Bad.", code="odd")),
    "not-found": lambda: _raise(NotFound()),
    "http404": lambda: _raise(Http404("x")),
    "django-denied": lambda: _raise(PermissionDenied()),
    "own": lambda: _raise(OutOfStock()),
    "own-structured": lambda: _raise(OutOfStock({"sku": "gone"})),
    "nameless": lambda: _raise(NamelessConflict("Clash.")),
    "crash": lambda: _raise(ValueError("internal")),
    "plain-errors": lambda: Response({"name": ["bad"]}, status=400),
    "status-only": lambda: Response(status=410),
    "status-unlisted": lambda: Response(status=418),
    "string": lambda: Response("Nope", status=409),
    "list": lambda: Response(["a"], status=400),
    "message-and-code": lambda: Response(
        {"message": "Nope", "code": "custom", "x": 1}, status=409
    ),
    "helper": lambda: StandardResponse.error("Nope", status_code=422),
    "helper-code": lambda: StandardResponse.error("Nope", code="mine", status_code=422),
}


class CaseView(APIView):
    def get(self, request, case):
        return CASES[case]()


class SuspiciousView(APIView):
    standard_responses = False

    def get(self, request, kind):
        raise {
            "suspicious": SuspiciousOperation("internal"),
            "crash": ValueError("internal"),
        }[kind]


def denied(request):
    raise PermissionDenied("internal")


urlpatterns = [
    path("case/<case>/", CaseView.as_view()),
    path("denied/", denied),
    path("outside/<kind>/", SuspiciousView.as_view()),
]
handler400 = "drf_standardized_responses.views.bad_request"
handler403 = "drf_standardized_responses.views.permission_denied"
handler404 = "drf_standardized_responses.views.page_not_found"
handler500 = "drf_standardized_responses.views.server_error"

pytestmark = pytest.mark.urls(__name__)


def configure(**values):
    return override_settings(DRF_STANDARDIZED_RESPONSES=values)


def get(case):
    return APIClient(raise_request_exception=False).get(f"/case/{case}/")


# --- Codes ------------------------------------------------------------------


@pytest.mark.parametrize(
    ("case", "code"),
    [
        ("raise-validation", "validation_error"),
        ("return-validation", "validation_error"),
        ("validation-string", "validation_error"),
        ("not-found", "not_found"),
        ("http404", "not_found"),
        ("django-denied", "permission_denied"),
        ("own", "out_of_stock"),
        ("own-structured", "out_of_stock"),
        ("nameless", "conflict"),
        ("crash", "server_error"),
        ("plain-errors", "bad_request"),
        ("status-only", "gone"),
        ("status-unlisted", "error"),
        ("string", "conflict"),
        ("list", "bad_request"),
        ("message-and-code", "custom"),
        ("helper", "unprocessable_content"),
        ("helper-code", "mine"),
    ],
)
def test_code(case, code):
    with configure(ERROR_CODES=True):
        assert get(case).json()["code"] == code
    with configure(ERROR_FORMAT="problem"):
        assert get(case).json()["code"] == code


def test_codes_are_off_by_default():
    for case in CASES:
        body = get(case).json()
        assert "error_codes" not in body
        assert ("code" in body) == (case == "helper-code")
    assert get("message-and-code").json()["errors"] == {"code": "custom", "x": 1}


@pytest.mark.parametrize("case", ["raise-validation", "return-validation"])
def test_error_codes_follow_the_structure_of_errors(case):
    with configure(ERROR_CODES=True):
        body = get(case).json()
    assert body["errors"].keys() == {"name", "age"}
    assert body["error_codes"] == {"name": ["max_length"], "age": ["required"]}


def test_error_codes_are_left_out_when_there_are_none():
    with configure(ERROR_CODES=True):
        assert "error_codes" not in get("plain-errors").json()
        assert get("validation-string").json()["error_codes"] == ["odd"]


def test_a_401_that_became_a_403_keeps_its_code():
    # DRF changes the status when no authentication scheme can challenge.
    exc = NotAuthenticated()
    exc.status_code = 403
    assert code_for_exception(exc) == "not_authenticated"


def test_codes_in_nested_lists():
    detail = ErrorDetail("m", code="c")
    assert codes_in([{}, {"a": [detail]}]) == [{}, {"a": ["c"]}]
    assert codes_in([detail, "no code"]) is None
    assert codes_in({"a": 1}) is None


def test_status_codes_match_the_codes_of_drf():
    from rest_framework import exceptions

    for exception in (
        exceptions.NotAuthenticated,
        exceptions.PermissionDenied,
        exceptions.NotFound,
        exceptions.MethodNotAllowed,
        exceptions.NotAcceptable,
        exceptions.UnsupportedMediaType,
        exceptions.Throttled,
    ):
        assert STATUS_CODES[exception.status_code] == exception.default_code


# --- Problem details --------------------------------------------------------


def test_problem_details():
    with configure(ERROR_FORMAT="problem"):
        response = get("raise-validation")
        assert response.status_code == 400
        assert response["Content-Type"] == "application/problem+json"
        assert response.json() == {
            "type": "about:blank",
            "title": "Bad Request",
            "status": 400,
            "detail": "Validation failed",
            "code": "validation_error",
            "errors": {
                "name": ["Ensure this field has no more than 3 characters."],
                "age": ["This field is required."],
            },
            "error_codes": {"name": ["max_length"], "age": ["required"]},
        }
        # Nothing internal, and no empty members.
        assert get("crash").json() == {
            "type": "about:blank",
            "title": "Internal Server Error",
            "status": 500,
            "detail": "Internal server error",
            "code": "server_error",
        }


def test_problem_type():
    with configure(
        ERROR_FORMAT="problem", PROBLEM_TYPE_URI="https://example.com/errors/{code}"
    ):
        assert get("own").json()["type"] == "https://example.com/errors/out_of_stock"


def test_problem_with_another_renderer():
    from rest_framework.renderers import BrowsableAPIRenderer
    from rest_framework.test import APIRequestFactory

    class View(APIView):
        renderer_classes = [BrowsableAPIRenderer]
        standard_responses = {"ERROR_FORMAT": "problem"}

        def get(self, request):
            raise NotFound

    response = View.as_view()(APIRequestFactory().get("/")).render()
    assert response["Content-Type"] == "text/html; charset=utf-8"


# --- Project-wide error views -----------------------------------------------


def message(status_code, text):
    return status_code, {"success": False, "message": text, "data": {}}


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("/nowhere/", message(404, "Not found.")),
        (
            "/denied/",
            message(403, "You do not have permission to perform this action."),
        ),
        ("/outside/suspicious/", message(400, "Request failed")),
        ("/outside/crash/", message(500, "Internal server error")),
    ],
)
def test_error_views(url, expected):
    client = Client(raise_request_exception=False)
    response = client.get(url)
    assert (response.status_code, response.json()) == expected
    assert response["Content-Type"] == "application/json"

    with configure(ERROR_FORMAT="problem"):
        assert client.get(url)["Content-Type"] == "application/problem+json"

    # Where the format does not apply, Django's own page is shown.
    with configure(SELECTOR=lambda view, request: False):
        response = client.get(url)
        assert response.status_code == expected[0]
        assert response["Content-Type"].startswith("text/html")


def test_error_views_pass_the_check_of_django():
    assert check_custom_error_handlers(None) == []
