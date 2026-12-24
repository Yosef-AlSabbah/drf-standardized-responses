"""Tests for the settings and for the ways a view can override them."""

import json

import pytest
from django.core.exceptions import ImproperlyConfigured
from django.http import Http404
from django.test import override_settings
from django.urls import path
from django.utils import translation
from django.utils.functional import lazystr
from rest_framework import viewsets
from rest_framework.decorators import action, api_view
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.generics import GenericAPIView
from rest_framework.response import Response
from rest_framework.routers import SimpleRouter
from rest_framework.test import APIClient
from rest_framework.views import APIView

from drf_standardized_responses.apps import check_settings
from drf_standardized_responses.conf import config_for, get_config
from drf_standardized_responses.decorators import standard_responses
from drf_standardized_responses.responses import StandardResponse


class PlainView(APIView):
    """Has no opinion of its own."""

    def get(self, request, case="ok"):
        if case == "invalid":
            raise ValidationError({"name": ["Bad."]})
        if case == "missing":
            raise Http404("No Secret matches the given query.")
        if case == "crash":
            raise ValueError("internal")
        if case == "none":
            return Response()
        if case == "hand-built":
            return Response({"success": True, "message": "m", "x": 1})
        if case == "helper":
            return StandardResponse.success({"id": 1})
        if case == "gone":
            return Response(status=204)
        return Response({"id": 1})


class OptedOut(PlainView):
    standard_responses = False


class OptedIn(PlainView):
    standard_responses = True


class Overridden(PlainView):
    standard_responses = {"KEYS": {"data": "result"}, "MESSAGES": {"success": "Yes"}}

    def post(self, request):
        return StandardResponse.success({"id": 1}, view=self)

    def put(self, request):
        return StandardResponse.error(view=self, status_code=409)


class ListView(GenericAPIView):
    queryset = [1, 2, 3]

    def get(self, request):
        return self.get_paginated_response(self.paginate_queryset(self.queryset))


class OptedOutList(ListView):
    standard_responses = False


class OverriddenList(ListView):
    standard_responses = {"KEYS": {"meta": "info"}}


@standard_responses(False)
@api_view(["GET"])
def function_view(request):
    return Response({"id": 1})


class PerAction(viewsets.ViewSet):
    standard_responses = None

    def list(self, request):
        return Response([1])

    @action(detail=False, standard_responses=False)
    def raw(self, request):
        return Response([1])


router = SimpleRouter()
router.register("actions", PerAction, basename="actions")

urlpatterns = [
    path("plain/", PlainView.as_view()),
    path("plain/<case>/", PlainView.as_view()),
    path("v2/plain/", PlainView.as_view()),
    path("out/", OptedOut.as_view()),
    path("out/<case>/", OptedOut.as_view()),
    path("in/", OptedIn.as_view()),
    path("overridden/", Overridden.as_view()),
    path("list/", ListView.as_view()),
    path("out-list/", OptedOutList.as_view()),
    path("overridden-list/", OverriddenList.as_view()),
    path("function/", function_view),
    *router.urls,
]

pytestmark = pytest.mark.urls(__name__)

WRAPPED = {"success": True, "message": "Operation successful", "data": {"id": 1}}


def configure(**values):
    return override_settings(DRF_STANDARDIZED_RESPONSES=values)


def get(url, **kwargs):
    client = APIClient(raise_request_exception=False)
    return client.get(url, **kwargs).json()


# --- Settings ---------------------------------------------------------------


def test_keys():
    with configure(
        KEYS={"success": "ok", "message": "msg", "data": "result", "errors": "problems"}
    ):
        assert get("/plain/") == {
            "ok": True,
            "msg": "Operation successful",
            "result": {"id": 1},
        }
        assert get("/plain/invalid/") == {
            "ok": False,
            "msg": "Validation failed",
            "result": {},
            "problems": {"name": ["Bad."]},
        }


def test_optional_keys_can_be_left_out():
    with configure(KEYS={"success": None, "message": None}):
        assert get("/plain/") == {"data": {"id": 1}}
        assert get("/plain/invalid/") == {"data": {}, "errors": {"name": ["Bad."]}}
        # Without those keys nothing marks a dict as finished.
        assert get("/plain/hand-built/") == {
            "data": {"success": True, "message": "m", "x": 1}
        }
        # A body built by the helper is still recognised.
        assert get("/plain/helper/") == {"data": {"id": 1}}


def test_messages():
    messages = {"success": lazystr("Fine"), "validation_error": "Check the form"}
    with configure(MESSAGES=messages):
        assert get("/plain/")["message"] == "Fine"
        assert get("/plain/invalid/")["message"] == "Check the form"
        assert get("/plain/crash/")["message"] == "Internal server error"


def test_messages_are_translated_only_on_request():
    with translation.override("ar"):
        client = APIClient(headers={"accept-language": "ar"})
        assert client.get("/plain/").json()["message"] == "Operation successful"
        with configure(TRANSLATE_MESSAGES=True):
            assert client.get("/plain/").json()["message"] == "تمت العملية بنجاح"
        with configure(TRANSLATE_MESSAGES=True, MESSAGES={"success": ""}):
            assert client.get("/plain/").json()["message"] == ""


def test_every_default_message_has_an_arabic_translation():
    from drf_standardized_responses.conf import DEFAULT_MESSAGES

    with translation.override("ar"), configure(TRANSLATE_MESSAGES=True):
        for name, default in DEFAULT_MESSAGES.items():
            assert get_config().message(name) != default


def test_empty_data():
    with configure(EMPTY_DATA=None):
        assert get("/plain/none/")["data"] is None
        assert get("/plain/invalid/")["data"] is None


def test_empty_data_is_not_shared_between_responses():
    StandardResponse.success().data["data"]["leak"] = 1
    assert StandardResponse.success().data["data"] == {}


def test_data_can_be_left_out_of_errors():
    with configure(DATA_IN_ERRORS=False):
        assert "data" not in get("/plain/invalid/")
        assert "data" in get("/plain/none/")


def test_strict_envelope_detection():
    assert get("/plain/hand-built/") == {"success": True, "message": "m", "x": 1}
    with configure(STRICT_ENVELOPE_DETECTION=True):
        assert get("/plain/hand-built/")["data"] == {
            "success": True,
            "message": "m",
            "x": 1,
        }
        assert get("/plain/helper/") == WRAPPED


def test_http404_message_can_be_hidden():
    assert get("/plain/missing/")["message"] == "No Secret matches the given query."
    with configure(EXPOSE_HTTP404_MESSAGE=False):
        assert get("/plain/missing/")["message"] == str(NotFound.default_detail)


@pytest.mark.parametrize(
    ("value", "debug", "raises"),
    [
        ("respond", False, False),
        ("respond", True, False),
        ("raise", False, True),
        ("raise", True, True),
        ("raise_in_debug", False, False),
        ("raise_in_debug", True, True),
    ],
)
def test_unhandled_exceptions(value, debug, raises, settings):
    settings.DEBUG = debug
    client = APIClient(raise_request_exception=False)
    with configure(UNHANDLED_EXCEPTIONS=value):
        response = client.get("/plain/crash/")
    assert response.status_code == 500
    assert response.headers["Content-Type"].startswith("application/json") != raises
    if raises and debug:
        # Django's debug page. DRF asks for its plain text form for an API client.
        assert b"ValueError" in response.content


# --- Choosing per view ------------------------------------------------------


def test_view_can_opt_out():
    assert get("/out/") == {"id": 1}
    assert get("/out/invalid/") == {"name": ["Bad."]}
    assert get("/out/missing/") == {"detail": "No Secret matches the given query."}
    with pytest.raises(ValueError, match="internal"):
        APIClient().get("/out/crash/")


def test_opted_out_list_uses_the_format_of_drf():
    assert get("/out-list/?page_size=2") == {
        "count": 3,
        "next": "http://testserver/out-list/?page=2&page_size=2",
        "previous": None,
        "results": [1, 2],
    }


def test_opted_out_list_in_the_browsable_api():
    from drf_standardized_responses.pagination import StandardPagination

    assert StandardPagination().get_results({"data": [1]}) == [1]
    with configure(ENABLED=False):
        assert StandardPagination().get_results({"results": [1]}) == [1]


def test_adopting_one_view_at_a_time():
    with configure(ENABLED=False):
        assert get("/plain/") == {"id": 1}
        assert get("/in/") == WRAPPED
        # A dict of overrides turns the format on too.
        assert get("/overridden/")["result"] == {"id": 1}


def test_view_overrides_are_merged_with_the_project():
    with configure(KEYS={"message": "msg"}, MESSAGES={"error": "No"}):
        expected = {"success": True, "msg": "Yes", "result": {"id": 1}}
        assert get("/overridden/") == expected
        client = APIClient()
        assert client.post("/overridden/").json() == expected
        assert client.put("/overridden/").json() == {
            "success": False,
            "msg": "No",
            "result": {},
        }


def test_overrides_reach_the_pagination():
    assert get("/overridden-list/")["info"]["pagination"]["count"] == 3


def test_function_view():
    assert get("/function/") == {"id": 1}


def test_decorator_needs_a_drf_view():
    with pytest.raises(TypeError, match="above @api_view"):
        standard_responses(False)(lambda request: None)


def test_one_action_of_a_viewset():
    assert get("/actions/")["data"] == [1]
    assert get("/actions/raw/") == [1]


def only_v2(view, request):
    """A selector, as a project would write it."""
    if request is None:
        return None
    return request.path.startswith("/v2/")


def test_selector():
    with configure(SELECTOR=f"{__name__}.only_v2"):
        assert get("/plain/") == {"id": 1}
        assert get("/v2/plain/") == WRAPPED
        # The view itself has the last word.
        assert get("/in/") == WRAPPED


def test_selector_can_return_overrides_or_nothing():
    with configure(SELECTOR=lambda view, request: {"KEYS": {"data": "d"}}):
        assert get("/plain/")["d"] == {"id": 1}
    with configure(SELECTOR=lambda view, request: None):
        assert get("/plain/") == WRAPPED


# --- Mistakes ---------------------------------------------------------------


@pytest.mark.parametrize(
    ("value", "message"),
    [
        ({"KEY": {}}, "unknown name 'KEY'"),
        ([], "must be a dict"),
        ({"ENABLED": "yes"}, "must be True or False"),
        ({"KEYS": "data"}, "must be a dict"),
        ({"KEYS": {"datum": "d"}}, "unknown name 'datum'"),
        ({"KEYS": {"data": None}}, "cannot be None"),
        ({"KEYS": {"data": "message"}}, "the same key"),
        ({"MESSAGES": "Hi"}, "must be a dict"),
        ({"MESSAGES": {"succes": "x"}}, "unknown name 'succes'"),
        ({"MESSAGES": {"success": 1}}, "must be text"),
        ({"SELECTOR": "no.such.thing"}, "No module named"),
        ({"SELECTOR": 3}, "must be a callable"),
        ({"UNHANDLED_EXCEPTIONS": "ignore"}, "must be one of respond, raise"),
        ({"PROBLEM_TYPE_URI": ""}, "must be text"),
        ({"ERROR_FORMAT": "xml"}, "must be one of envelope, problem"),
    ],
)
def test_mistakes_are_explained(value, message):
    with override_settings(DRF_STANDARDIZED_RESPONSES=value):
        with pytest.raises(ImproperlyConfigured, match=message):
            get_config()
        assert [error.id for error in check_settings()] == [
            "drf_standardized_responses.E001"
        ]


def test_correct_settings_pass_the_check():
    assert check_settings() == []


@pytest.mark.parametrize("value", [{"SELECTOR": None}, "yes", {"NOPE": 1}])
def test_mistakes_in_a_view_are_explained(value):
    class View:
        standard_responses = value

    with pytest.raises(ImproperlyConfigured, match="standard_responses"):
        config_for(View())


def test_browsable_api_on_a_detail_view_with_a_paginator():
    # DRF asks the paginator for results although nothing was paginated.
    from django.test import RequestFactory
    from rest_framework.renderers import BrowsableAPIRenderer

    class Detail(GenericAPIView):
        queryset = []
        renderer_classes = [BrowsableAPIRenderer]

        def get(self, request):
            return Response({"id": 1})

    response = Detail.as_view()(RequestFactory().get("/"))
    assert response.render().status_code == 200


def test_body_of_the_helper_is_plain_json():
    response = StandardResponse.success({"a": 1})
    assert json.loads(json.dumps(response.data)) == {**WRAPPED, "data": {"a": 1}}


def test_explicit_none_message_is_still_null():
    assert StandardResponse.error(message=None).data["message"] is None
