"""Tests for request ids in bodies, headers and logs."""

import asyncio
import logging

import pytest
from django.http import HttpResponse
from django.test import AsyncClient, RequestFactory, override_settings
from django.urls import path
from rest_framework.exceptions import NotFound
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.test import APIClient
from rest_framework.views import APIView

from drf_standardized_responses.request_id import RequestIDFilter, get_request_id
from drf_standardized_responses.responses import StandardResponse

logger = logging.getLogger("tests.request_id")
META = {"version": 1}


class CaseView(APIView):
    def get(self, request, case):
        logger.warning("in the view")
        if case == "missing":
            raise NotFound
        if case == "meta":
            return StandardResponse.success(meta=META)
        if case == "hand-built":
            return Response({"success": True, "message": "m"})
        return Response({"id": 1})


async def async_view(request):
    await asyncio.sleep(0)
    logger.warning("in the view")
    return HttpResponse(request.request_id)


urlpatterns = [path("async/", async_view), path("<case>/", CaseView.as_view())]
pytestmark = pytest.mark.urls(__name__)

ON = override_settings(DRF_STANDARDIZED_RESPONSES={"REQUEST_ID": True})
MIDDLEWARE = override_settings(
    MIDDLEWARE=["drf_standardized_responses.request_id.RequestIDMiddleware"]
)


@ON
def test_id_in_bodies():
    client = APIClient(headers={"x-request-id": "abc-1"})
    assert client.get("/ok/").json()["meta"] == {"request_id": "abc-1"}
    assert client.get("/missing/").json()["meta"] == {"request_id": "abc-1"}
    assert client.get("/meta/").json()["meta"] == {"version": 1, "request_id": "abc-1"}
    assert META == {"version": 1}
    assert client.get("/hand-built/").json() == {"success": True, "message": "m"}


@override_settings(
    DRF_STANDARDIZED_RESPONSES={"REQUEST_ID": True, "ERROR_FORMAT": "problem"}
)
def test_id_in_a_problem():
    response = APIClient(headers={"x-request-id": "abc-1"}).get("/missing/")
    assert response.json()["request_id"] == "abc-1"
    assert response["Content-Type"] == "application/problem+json"


@ON
def test_renderer_without_a_request():
    from drf_standardized_responses.renderers import StandardResponseRenderer

    assert b"request_id" not in StandardResponseRenderer().render({"id": 1})


@ON
@MIDDLEWARE
def test_header_and_body_agree():
    response = APIClient().get("/ok/")
    assert len(response["X-Request-ID"]) == 32
    assert response.json()["meta"]["request_id"] == response["X-Request-ID"]


@MIDDLEWARE
def test_header_name():
    with override_settings(DRF_STANDARDIZED_RESPONSES={"REQUEST_ID_HEADER": "X-Trace"}):
        response = APIClient(headers={"x-trace": "t1"}).get("/ok/")
    assert response["X-Trace"] == "t1"
    assert "meta" not in response.json()


@pytest.mark.parametrize("value", ["", "a b", "a\nFORGED", "é", "x" * 129])
def test_unsafe_ids_are_replaced(value):
    request = RequestFactory().get("/", headers={"x-request-id": value})
    assert len(get_request_id(request)) == 32


def test_id_is_stable_and_shared_with_the_drf_request():
    request = RequestFactory().get("/")
    first = get_request_id(Request(request))
    assert get_request_id(request) == first
    request.request_id = "from elsewhere"
    assert get_request_id(Request(request)) == "from elsewhere"


class Capture(logging.Handler):
    def __init__(self):
        super().__init__()
        self.addFilter(RequestIDFilter())
        self.ids = []

    def emit(self, record):
        self.ids.append(record.request_id)


@pytest.fixture
def logged_ids():
    handler = Capture()
    logger.addHandler(handler)
    yield handler.ids
    logger.removeHandler(handler)


@MIDDLEWARE
def test_id_in_logs(logged_ids):
    APIClient(headers={"x-request-id": "abc-1"}).get("/ok/")
    logger.warning("outside a request")
    assert logged_ids == ["abc-1", "-"]


@MIDDLEWARE
def test_async_requests_do_not_mix_ids(logged_ids):
    async def run():
        names = [f"id-{n}" for n in range(5)]
        responses = await asyncio.gather(
            *(AsyncClient().get("/async/", headers={"x-request-id": n}) for n in names)
        )
        assert [r.content.decode() for r in responses] == names
        assert [r["X-Request-ID"] for r in responses] == names
        assert sorted(logged_ids) == names

    asyncio.run(run())
