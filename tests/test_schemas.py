"""
The documented schemas describe the real responses.

Each test asks the view for a response and checks it against the schema that
drf-spectacular generates for that view.
"""

import pytest
from django.contrib.auth.models import Group
from django.http import Http404
from django.test import override_settings
from django.urls import path
from drf_spectacular.generators import SchemaGenerator
from drf_spectacular.utils import OpenApiExample, OpenApiResponse, extend_schema
from drf_spectacular.validation import validate_schema
from jsonschema import Draft4Validator
from rest_framework import generics, serializers
from rest_framework.authentication import BasicAuthentication, SessionAuthentication
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.renderers import JSONRenderer
from rest_framework.response import Response
from rest_framework.test import APIClient
from rest_framework.views import APIView

from drf_standardized_responses.pagination import (
    StandardCursorPagination,
    StandardLimitOffsetPagination,
    StandardPagination,
)

pytestmark = [pytest.mark.urls(__name__), pytest.mark.django_db]


class GroupSerializer(serializers.ModelSerializer):
    class Meta:
        model = Group
        fields = ["id", "name"]


class NameErrors(serializers.Serializer):
    name = serializers.ListField(child=serializers.CharField())


class Documented:
    queryset = Group.objects.order_by("id")
    serializer_class = GroupSerializer


class PageList(Documented, generics.ListCreateAPIView):
    pagination_class = StandardPagination


class LimitList(Documented, generics.ListAPIView):
    pagination_class = StandardLimitOffsetPagination


class CursorList(Documented, generics.ListAPIView):
    class pagination_class(StandardCursorPagination):
        ordering = "id"


class DrfPageList(Documented, generics.ListAPIView):
    class pagination_class(PageNumberPagination):
        page_size = 2


class UnpaginatedList(Documented, generics.ListAPIView):
    pagination_class = None


class Detail(Documented, generics.RetrieveUpdateDestroyAPIView):
    pass


class Private(Documented, generics.RetrieveAPIView):
    authentication_classes = [BasicAuthentication]
    permission_classes = [IsAuthenticated]


class PrivateSession(Private):
    authentication_classes = [SessionAuthentication]


class OptedOut(PageList):
    standard_responses = False


class Renamed(PageList):
    standard_responses = {"KEYS": {"data": "result"}}


class PlainRenderer(PageList):
    renderer_classes = [JSONRenderer]
    pagination_class = None


class Declared(Documented, APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        responses={
            200: None,
            202: OpenApiResponse(
                GroupSerializer,
                examples=[
                    OpenApiExample("one", value={"id": 1, "name": "a"}),
                    OpenApiExample("linked", external_value="https://example.com/x"),
                ],
            ),
            400: NameErrors,
            404: OpenApiResponse(description="No such thing"),
        }
    )
    def get(self, request, case):
        if case == "missing":
            raise Http404
        if case == "invalid":
            raise serializers.ValidationError({"name": ["Bad."]})
        return Response()


@extend_schema(examples=[OpenApiExample("one", value={"id": 1, "name": "a"})])
class WithExample(PageList):
    pass


urlpatterns = [
    path("page/", PageList.as_view()),
    path("limit/", LimitList.as_view()),
    path("cursor/", CursorList.as_view()),
    path("drf-page/", DrfPageList.as_view()),
    path("unpaginated/", UnpaginatedList.as_view()),
    path("detail/<int:pk>/", Detail.as_view()),
    path("private/<int:pk>/", Private.as_view()),
    path("private-session/<int:pk>/", PrivateSession.as_view()),
    path("out/", OptedOut.as_view()),
    path("renamed/", Renamed.as_view()),
    path("plain/", PlainRenderer.as_view()),
    path("declared/<case>/", Declared.as_view()),
    path("example/", WithExample.as_view()),
]


@pytest.fixture(autouse=True)
def groups():
    Group.objects.bulk_create(Group(name=f"g{n}") for n in range(25))


def generate():
    schema = SchemaGenerator().get_schema(request=None, public=True)
    validate_schema(schema)
    return schema


def configure(**values):
    return override_settings(DRF_STANDARDIZED_RESPONSES=values)


def close(node):
    """Forbid undocumented members, and spell nullable as JSON Schema does."""
    if isinstance(node, list):
        return [close(item) for item in node]
    if not isinstance(node, dict):
        return node
    node = {key: close(value) for key, value in node.items()}
    if node.get("type") == "object" and "properties" in node:
        node.setdefault("additionalProperties", False)
    if node.pop("nullable", False):
        node["type"] = [node["type"], "null"]
    return node


def check(schema, url, template=None, method="get", client=None, data=None):
    """Request the URL and validate the response against its documented schema."""
    response = getattr(client or APIClient(), method)(url, data)
    operation = schema["paths"][template or url.partition("?")[0]][method]
    documented = operation["responses"][str(response.status_code)]
    if not response.content:
        assert "content" not in documented
        return response
    media_type = response["Content-Type"].partition(";")[0]
    body_schema = close(
        {**documented["content"][media_type]["schema"]}
        | {"components": schema["components"]}
    )
    if "$ref" in body_schema:
        body_schema = {
            "allOf": [{"$ref": body_schema["$ref"]}],
            "components": body_schema["components"],
        }
    Draft4Validator(body_schema).validate(response.json())
    return response


CONFIGURATIONS = [
    {},
    {"ERROR_CODES": True, "REQUEST_ID": True, "DATA_IN_ERRORS": False},
    {"ERROR_FORMAT": "problem"},
    {"ERROR_FORMAT": "problem", "REQUEST_ID": True},
    {"KEYS": {"success": None, "message": "msg", "meta": "info"}},
]


@pytest.mark.parametrize("values", CONFIGURATIONS)
def test_responses_match_their_schemas(values):
    pk = Group.objects.first().pk
    with configure(**values):
        schema = generate()
        for url in (
            "/page/",
            "/page/?page=2",
            "/limit/?limit=5&offset=5",
            "/cursor/",
            "/drf-page/",
            "/unpaginated/",
            "/out/",
            "/renamed/",
            "/plain/",
        ):
            assert check(schema, url).status_code == 200

        detail = "/detail/{id}/"
        assert check(schema, f"/detail/{pk}/", detail).status_code == 200
        assert check(schema, "/detail/0/", detail).status_code == 404
        assert (
            check(schema, f"/detail/{pk}/", detail, "put", data={}).status_code == 400
        )
        assert check(schema, f"/detail/{pk}/", detail, "delete").status_code == 204

        created = check(schema, "/page/", method="post", data={"name": "new"})
        assert created.status_code == 201
        assert check(schema, "/page/", method="post", data={}).status_code == 400

        assert check(schema, "/private/1/", "/private/{id}/").status_code == 401
        assert (
            check(schema, "/private-session/1/", "/private-session/{id}/").status_code
            == 403
        )

        for case, status in (("ok", 200), ("missing", 404), ("invalid", 400)):
            response = check(schema, f"/declared/{case}/", "/declared/{case}/")
            assert response.status_code == status


def test_error_statuses():
    paths = generate()["paths"]
    assert set(paths["/page/"]["get"]["responses"]) == {"200"}
    assert set(paths["/page/"]["post"]["responses"]) == {"201", "400"}
    assert set(paths["/detail/{id}/"]["get"]["responses"]) == {"200", "404"}
    private = set(paths["/private/{id}/"]["get"]["responses"])
    assert private == {"200", "401", "403", "404"}
    session = set(paths["/private-session/{id}/"]["get"]["responses"])
    assert session == {"200", "403", "404"}
    # DRF's own format is described by drf-spectacular alone.
    assert set(paths["/out/"]["post"]["responses"]) == {"201"}
    assert set(paths["/plain/"]["post"]["responses"]) == {"201"}


def test_declared_responses_are_kept():
    responses = generate()["paths"]["/declared/{case}/"]["get"]["responses"]
    assert responses["404"]["description"] == "No such thing"
    errors = responses["400"]["content"]["application/json"]["schema"]["properties"]
    assert errors["errors"] == {"$ref": "#/components/schemas/NameErrors"}


def test_examples_show_the_whole_body():
    paths = generate()["paths"]
    declared = paths["/declared/{case}/"]["get"]["responses"]["202"]["content"]
    examples = declared["application/json"]["examples"]
    assert examples["One"]["value"] == {
        "success": True,
        "message": "Operation successful",
        "data": {"id": 1, "name": "a"},
    }
    assert "value" not in examples["Linked"]

    page = paths["/example/"]["get"]["responses"]["200"]["content"]
    value = page["application/json"]["examples"]["One"]["value"]
    assert value["data"] == [{"id": 1, "name": "a"}]
    assert value["meta"]["pagination"]["count"] == 123


def test_selector_sees_the_path():
    def only_limit(view, request):
        return request.path.startswith("/limit/")

    with configure(SELECTOR=only_limit):
        schema = generate()
        assert "success" not in check(schema, "/page/").json()
        assert "success" in check(schema, "/limit/").json()
