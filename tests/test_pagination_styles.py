"""Tests for limit-offset, cursor and custom pagination in the standard format."""

import pytest
from django.contrib.auth.models import Group
from django.test import override_settings
from django.urls import path
from rest_framework import generics, serializers
from rest_framework.pagination import BasePagination
from rest_framework.test import APIClient

from drf_standardized_responses.pagination import (
    StandardCursorPagination,
    StandardLimitOffsetPagination,
    StandardPaginationMixin,
)


class GroupSerializer(serializers.ModelSerializer):
    class Meta:
        model = Group
        fields = ["name"]


class GroupList(generics.ListAPIView):
    queryset = Group.objects.order_by("id")
    serializer_class = GroupSerializer


class ById(StandardCursorPagination):
    ordering = "id"


class FirstTwo(StandardPaginationMixin, BasePagination):
    """The smallest pagination a project could write."""

    def paginate_queryset(self, queryset, request, view=None):
        self.request = request
        return list(queryset[:2])

    def get_pagination_meta(self):
        return {"more": True}


urlpatterns = [
    path("limit/", GroupList.as_view(pagination_class=StandardLimitOffsetPagination)),
    path("cursor/", GroupList.as_view(pagination_class=ById)),
    path("custom/", GroupList.as_view(pagination_class=FirstTwo)),
]

pytestmark = [pytest.mark.urls(__name__), pytest.mark.django_db]


@pytest.fixture(autouse=True)
def groups():
    Group.objects.bulk_create(Group(name=f"g{n:03}") for n in range(120))


def names(body):
    return [item["name"] for item in body["data"]]


def test_limit_offset():
    body = APIClient().get("/limit/?limit=2&offset=4").json()
    assert names(body) == ["g004", "g005"]
    assert body["meta"]["pagination"] == {
        "next": "http://testserver/limit/?limit=2&offset=6",
        "previous": "http://testserver/limit/?limit=2&offset=2",
        "count": 120,
        "limit": 2,
        "offset": 4,
    }


@pytest.mark.parametrize(
    ("url", "size"),
    [
        ("/limit/", 10),
        ("/limit/?limit=999", 100),
        ("/cursor/", 10),
        ("/cursor/?page_size=999", 100),
    ],
)
def test_page_sizes(url, size):
    assert len(APIClient().get(url).json()["data"]) == size


def test_offset_beyond_the_end():
    body = APIClient().get("/limit/?offset=500").json()
    assert body["data"] == []
    assert body["meta"]["pagination"]["next"] is None


def test_cursor_links_visit_every_item_once():
    url, seen = "/cursor/?page_size=50", []
    while url:
        body = APIClient().get(url).json()
        assert set(body["meta"]["pagination"]) == {"next", "previous", "page_size"}
        seen += names(body)
        url = body["meta"]["pagination"]["next"]
    assert seen == [f"g{n:03}" for n in range(120)]


def test_opting_out_gives_the_format_of_drf():
    with override_settings(DRF_STANDARDIZED_RESPONSES={"ENABLED": False}):
        assert set(APIClient().get("/limit/").json()) == {
            "count",
            "next",
            "previous",
            "results",
        }
        assert set(APIClient().get("/cursor/").json()) == {
            "next",
            "previous",
            "results",
        }


def test_custom_pagination():
    body = APIClient().get("/custom/").json()
    assert names(body) == ["g000", "g001"]
    assert body["meta"] == {"pagination": {"more": True}}


def test_custom_pagination_must_describe_itself():
    with pytest.raises(NotImplementedError):
        StandardPaginationMixin().get_pagination_meta()
    with pytest.raises(NotImplementedError):
        FirstTwo().get_paginated_response_schema({})
