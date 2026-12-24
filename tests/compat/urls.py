"""Views whose exact JSON is pinned by ``test_json_compat``."""

from django.contrib.auth.models import Group
from django.core.exceptions import PermissionDenied as DjangoPermissionDenied
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.urls import path
from rest_framework import exceptions, generics, serializers
from rest_framework.authentication import BasicAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from drf_standardized_responses.pagination import StandardPagination
from drf_standardized_responses.responses import StandardResponse


class PersonSerializer(serializers.Serializer):
    name = serializers.CharField()


def _raise(exc):
    raise exc


def _invalid_serializer():
    serializer = PersonSerializer(data={})
    serializer.is_valid()
    return Response(serializer.errors, status=400)


CASES = {
    # Success
    "dict": lambda: Response({"id": 1}),
    "list": lambda: Response([1, 2]),
    "empty-list": lambda: Response([]),
    "string": lambda: Response("text"),
    "zero": lambda: Response(0),
    "false": lambda: Response(False),
    "none": lambda: Response(),
    "created": lambda: Response({"id": 1}, status=201),
    "no-content": lambda: Response(status=204),
    "helper": lambda: StandardResponse.success({"id": 1}, "Done", {"v": 1}, 201),
    "helper-none": lambda: StandardResponse.success(),
    # Payloads that look like the envelope
    "hand-built": lambda: Response({"success": True, "message": "Done", "token": "t"}),
    "lookalike": lambda: Response({"success": 3, "message": "text", "id": 4}),
    # Errors returned by the view
    "error-detail": lambda: Response({"detail": "Nope"}, status=404),
    "error-message": lambda: Response(
        {"message": "Nope", "field": ["bad"]}, status=400
    ),
    "error-message-only": lambda: Response({"message": "Nope"}, status=409),
    "error-string": lambda: Response("Nope", status=400),
    "error-list": lambda: Response(["a", "b"], status=400),
    "error-empty": lambda: Response(status=400),
    "error-serializer": _invalid_serializer,
    "error-helper": lambda: StandardResponse.error("Nope", {"a": ["b"]}, 422),
    # Errors raised by the view
    "raise-validation-dict": lambda: _raise(
        exceptions.ValidationError({"name": ["Bad."]})
    ),
    "raise-validation-string": lambda: _raise(exceptions.ValidationError("Bad.")),
    "raise-not-found": lambda: _raise(exceptions.NotFound()),
    "raise-throttled": lambda: _raise(exceptions.Throttled(wait=5)),
    "raise-structured-409": lambda: _raise(Conflict({"version": "stale"})),
    "raise-http404": lambda: _raise(Http404("No such page")),
    "raise-http404-empty": lambda: _raise(Http404()),
    "raise-get-object-or-404": lambda: get_object_or_404(Group, pk=0),
    "raise-django-permission-denied": lambda: _raise(
        DjangoPermissionDenied("internal")
    ),
    "raise-unexpected": lambda: _raise(ValueError("internal")),
}


class Conflict(exceptions.APIException):
    status_code = 409


class CaseView(APIView):
    def get(self, request, case):
        return CASES[case]()


class PrivateView(APIView):
    authentication_classes = [BasicAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response({})


class GroupSerializer(serializers.ModelSerializer):
    class Meta:
        model = Group
        fields = ["name"]


class GroupListView(generics.ListAPIView):
    queryset = Group.objects.order_by("name")
    serializer_class = GroupSerializer
    pagination_class = StandardPagination


urlpatterns = [
    path("case/<case>/", CaseView.as_view()),
    path("private/", PrivateView.as_view()),
    path("groups/", GroupListView.as_view()),
]
