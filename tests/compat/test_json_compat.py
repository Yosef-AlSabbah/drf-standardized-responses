"""
The JSON this package produces with no settings, byte for byte.

Existing clients depend on these bodies. A diff in this file is a change every
user sees when they upgrade, so it needs a reason in the pull request and an
entry in the changelog. Behaviour marked "Known bug" is pinned so that the fix
shows up as a diff too.
"""

import pytest
from django.contrib.auth.models import Group
from rest_framework.test import APIClient

pytestmark = [pytest.mark.urls("tests.compat.urls"), pytest.mark.django_db]

OK = '{"success":true,"message":"Operation successful","data":%s}'
FAIL = '{"success":false,"message":"%s","data":{}}'
FAIL_WITH = '{"success":false,"message":"%s","data":{},"errors":%s}'

EXPECTED = {
    "dict": (200, OK % '{"id":1}'),
    "list": (200, OK % "[1,2]"),
    "empty-list": (200, OK % "[]"),
    "string": (200, OK % '"text"'),
    "zero": (200, OK % "0"),
    "false": (200, OK % "false"),
    "none": (200, OK % "{}"),
    "created": (201, OK % '{"id":1}'),
    "helper": (201, '{"success":true,"message":"Done","data":{"id":1},"meta":{"v":1}}'),
    "helper-none": (200, OK % "{}"),
    "hand-built": (200, '{"success":true,"message":"Done","token":"t"}'),
    "lookalike": (200, '{"success":3,"message":"text","id":4}'),
    "error-detail": (404, FAIL_WITH % ("An error occurred", '{"detail":"Nope"}')),
    "error-message": (400, FAIL_WITH % ("Nope", '{"field":["bad"]}')),
    "error-message-only": (409, FAIL % "Nope"),
    "error-string": (400, FAIL % "Nope"),
    # Known bug: the Python repr of a list is sent as the message.
    "error-list": (400, FAIL % "['a', 'b']"),
    "error-empty": (400, FAIL % "An error occurred"),
    "error-serializer": (
        400,
        FAIL_WITH % ("An error occurred", '{"name":["This field is required."]}'),
    ),
    "error-helper": (422, FAIL_WITH % ("Nope", '{"a":["b"]}')),
    "raise-validation-dict": (400, FAIL_WITH % ("Validation failed", '{"name":["Bad."]}')),
    "raise-validation-string": (400, FAIL_WITH % ("Validation failed", '["Bad."]')),
    "raise-not-found": (404, FAIL % "Not found."),
    "raise-throttled": (429, FAIL % "Request was throttled. Expected available in 5 seconds."),
    "raise-structured-409": (409, FAIL_WITH % ("Request failed", '{"version":"stale"}')),
    "raise-http404": (404, FAIL % "No such page"),
    # Known bug: the message is empty.
    "raise-http404-empty": (404, FAIL % ""),
    "raise-get-object-or-404": (404, FAIL % "No Group matches the given query."),
    "raise-django-permission-denied": (403, FAIL % "Request failed"),
    "raise-unexpected": (500, FAIL % "Internal server error"),
}


@pytest.fixture
def client():
    return APIClient(raise_request_exception=False)


@pytest.mark.parametrize("case", EXPECTED)
def test_body(client, case):
    response = client.get(f"/case/{case}/")
    assert (response.status_code, response.content.decode()) == EXPECTED[case]


def test_no_content_is_rendered_with_a_body(client):
    # Known bug: a 204 must not have a body. The test client strips it on the
    # way out, so look at what the renderer produced.
    response = client.get("/case/no-content/")
    assert response.status_code == 204
    assert response.renderer_context["response"].rendered_content.decode() == OK % "{}"


def test_authentication_error(client):
    response = client.get("/private/")
    assert response.status_code == 401
    assert response.content.decode() == (
        FAIL % "Authentication credentials were not provided."
    )
    # Known bug: RFC 9110 requires this header on a 401.
    assert "WWW-Authenticate" not in response


def test_throttled_headers(client):
    # Known bug: DRF sets Retry-After and it is lost.
    assert "Retry-After" not in client.get("/case/raise-throttled/")


def test_pagination(client):
    Group.objects.bulk_create(Group(name=f"g{n:02}") for n in range(5))
    response = client.get("/groups/?page=2&page_size=2")
    assert response.content.decode() == (
        '{"success":true,"message":"Operation successful",'
        '"data":[{"name":"g02"},{"name":"g03"}],"meta":{"pagination":{'
        '"next":"http://testserver/groups/?page=3&page_size=2",'
        '"previous":"http://testserver/groups/?page_size=2",'
        '"count":5,"current_page":2,"total_pages":3,"page_size":2}}}'
    )


def test_pagination_beyond_the_last_page(client):
    response = client.get("/groups/?page=9")
    assert response.status_code == 404
    assert response.content.decode() == FAIL % "Invalid page."
