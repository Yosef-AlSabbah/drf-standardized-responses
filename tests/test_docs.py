"""The documentation has to keep up with the code."""

import json
import re
from importlib import import_module
from pathlib import Path

import pytest
from django.test import override_settings
from jsonschema import Draft202012Validator
from rest_framework.test import APIClient

from drf_standardized_responses.codes import STATUS_CODES, VALIDATION_ERROR
from drf_standardized_responses.conf import (
    DEFAULT_KEYS,
    DEFAULT_MESSAGES,
    ResponseSettings,
)
from tests.compat.urls import CASES

DOCS = Path(__file__).parent.parent / "docs"


@pytest.mark.parametrize("name", ResponseSettings.__annotations__)
def test_every_setting_has_a_section(name):
    assert f"### `{name}`\n" in (DOCS / "settings.md").read_text()


def test_every_key_and_message_is_listed():
    text = (DOCS / "settings.md").read_text()
    for key in DEFAULT_KEYS:
        assert f'"{key}": ' in text
    for name, message in DEFAULT_MESSAGES.items():
        assert f"| `{name}` | `{message}` |" in text


def test_every_status_code_is_listed():
    text = (DOCS / "errors.md").read_text()
    for status, code in STATUS_CODES.items():
        assert f"| {status} | `{code}` |" in text


def test_readme_lists_every_setting():
    text = (DOCS.parent / "README.md").read_text()
    for name in ResponseSettings.__annotations__:
        assert f"| `{name}` |" in text


def test_public_names_exist():
    rows = re.findall(
        r"^\| `(\w+)` \| (`.+`) \|$", (DOCS / "compatibility.md").read_text(), re.M
    )
    assert len(rows) == 11
    for module, names in rows:
        imported = import_module(f"drf_standardized_responses.{module}")
        for name in re.findall(r"`(\w+)`", names):
            value = getattr(imported, name)
            assert value.__doc__ or not callable(value)


def test_specification_defines_every_code():
    text = (DOCS / "specification.md").read_text()
    for code in [*STATUS_CODES.values(), VALIDATION_ERROR]:
        assert f"| `{code}` |" in text


SCHEMA = json.loads((DOCS / "response.schema.json").read_text())


def specification_examples():
    text = (DOCS / "specification.md").read_text()
    return [json.loads(block) for block in re.findall(r"```json\n(.*?)```", text, re.S)]


def test_specification_examples_follow_the_schema():
    examples = specification_examples()
    assert len(examples) == 3
    Draft202012Validator.check_schema(SCHEMA)
    for example in examples:
        Draft202012Validator(SCHEMA).validate(example)


@pytest.mark.django_db
@pytest.mark.urls("tests.compat.urls")
@pytest.mark.parametrize(
    "values", [{}, {"ERROR_CODES": True, "REQUEST_ID": True}, {"DATA_IN_ERRORS": False}]
)
def test_responses_follow_the_specification(values):
    client = APIClient(raise_request_exception=False)
    urls = [f"/case/{case}/" for case in CASES if case != "no-content"]
    with override_settings(
        DRF_STANDARDIZED_RESPONSES={"STRICT_ENVELOPE_DETECTION": True, **values}
    ):
        for url in [*urls, "/private/", "/groups/", "/groups/?page=9"]:
            response = client.get(url)
            Draft202012Validator(SCHEMA).validate(response.json())
            assert response.json()["success"] is (response.status_code < 400)


@pytest.mark.parametrize(
    "body",
    [
        {"message": "m", "data": {}},
        {"success": True, "message": "m"},
        {"success": True, "message": "m", "data": {}, "errors": ["e"]},
        {"success": False, "message": "m", "data": {"a": 1}},
        {"success": False, "message": "m", "errors": {"a": [1]}},
        {"success": False, "message": "m", "code": "Not a code"},
        {"success": False, "message": "m", "error_codes": ["a"]},
        {"success": True, "message": "m", "data": [], "meta": {"pagination": {}}},
    ],
)
def test_schema_rejects_other_bodies(body):
    assert not Draft202012Validator(SCHEMA).is_valid(body)
