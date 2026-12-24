"""The package works with asynchronous views, which the adrf package adds to DRF."""

import asyncio
import sys

import django
import pytest
from adrf.views import APIView
from django.core.signals import got_request_exception
from django.test import AsyncClient
from django.urls import path
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from drf_standardized_responses.testing import assert_error, assert_success


class AsyncView(APIView):
    async def get(self, request, case):
        await asyncio.sleep(0)
        if case == "invalid":
            raise ValidationError({"name": ["Bad."]})
        if case == "crash":
            raise ValueError("internal")
        return Response({"id": 1})


class AsyncOptedOut(AsyncView):
    standard_responses = False


urlpatterns = [
    path("out/<case>/", AsyncOptedOut.as_view()),
    path("<case>/", AsyncView.as_view()),
]
pytestmark = pytest.mark.urls(__name__)


def get(url):
    return asyncio.run(AsyncClient(raise_request_exception=False).get(url))


def test_responses():
    assert assert_success(get("/ok/")) == {"id": 1}
    assert_error(get("/invalid/"), status=400, fields=["name"])
    assert get("/out/ok/").json() == {"id": 1}


def test_unexpected_exception_is_reported():
    received = []

    def receiver(sender, request, **kwargs):
        received.append((request.path, sys.exc_info()[0]))

    got_request_exception.connect(receiver)
    try:
        assert_error(get("/crash/"), status=500)
    finally:
        got_request_exception.disconnect(receiver)
    assert received == [("/crash/", ValueError)]


@pytest.mark.skipif(
    django.VERSION < (5, 0), reason="Django 5.0 added asynchronous receivers"
)
def test_asynchronous_receiver_of_the_signal():
    received = []

    async def receiver(sender, request, **kwargs):
        received.append(request.path)

    got_request_exception.connect(receiver)
    try:
        assert_error(get("/crash/"), status=500)
    finally:
        got_request_exception.disconnect(receiver)
    assert received == ["/crash/"]
