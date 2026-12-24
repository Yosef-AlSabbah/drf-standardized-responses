"""
An unexpected exception becomes a JSON response without being hidden.

Everything Django would have done with the exception still has to happen.
"""

import sys

import pytest
from django.contrib.auth.models import Group
from django.core.signals import got_request_exception
from django.db import connection
from django.http import Http404
from django.test import Client
from django.urls import Resolver404, path
from rest_framework.response import Response
from rest_framework.views import APIView

from drf_standardized_responses.exceptions import standardized_exception_handler


class WriteThenFail(APIView):
    def get(self, request):
        Group.objects.create(name="partial")
        raise ValueError("internal")


class WriteThenSucceed(APIView):
    def get(self, request):
        Group.objects.create(name="complete")
        return Response({})


urlpatterns = [
    path("fail/", WriteThenFail.as_view()),
    path("succeed/", WriteThenSucceed.as_view()),
]

pytestmark = pytest.mark.urls(__name__)


@pytest.fixture
def atomic_requests():
    # The handler reads this from the live connection, so override_settings is
    # too late.
    connection.settings_dict["ATOMIC_REQUESTS"] = True
    yield
    connection.settings_dict["ATOMIC_REQUESTS"] = False


@pytest.mark.django_db(transaction=True)
def test_partial_writes_are_rolled_back(atomic_requests):
    client = Client(raise_request_exception=False)
    assert client.get("/fail/").status_code == 500
    assert client.get("/succeed/").status_code == 200
    assert list(Group.objects.values_list("name", flat=True)) == ["complete"]


@pytest.mark.django_db
def test_error_trackers_are_told(caplog):
    received = []

    def receiver(sender, request, **kwargs):
        received.append((request, sys.exc_info()[1]))

    got_request_exception.connect(receiver)
    try:
        response = Client(raise_request_exception=False).get("/fail/")
    finally:
        got_request_exception.disconnect(receiver)

    assert response.json()["message"] == "Internal server error"
    [(request, exception)] = received
    # Django's own request, as every receiver expects.
    assert request is response.wsgi_request
    # Error trackers read the exception from here.
    assert repr(exception) == "ValueError('internal')"
    # And the traceback is logged.
    records = [
        r for r in caplog.records if r.name.startswith("drf_standardized_responses")
    ]
    assert [r.exc_info[0] for r in records] == [ValueError]


@pytest.mark.django_db
def test_test_client_raises_as_it_does_for_any_django_view():
    with pytest.raises(ValueError, match="internal"):
        Client().get("/fail/")


@pytest.mark.parametrize(
    "exc", [Http404(), Http404(""), Resolver404({"tried": ["secret/"]})]
)
def test_http404_without_a_message(exc):
    assert standardized_exception_handler(exc, {}).data["message"] == "Not found."
