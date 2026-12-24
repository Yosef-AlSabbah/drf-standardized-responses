"""
Assertions for tests of an API that uses the standard format.

They work with pytest and with ``unittest``, and with the responses of any Django or
DRF test client. They follow the settings, so renaming a field does not break the tests.

Example:
    ::

        from drf_standardized_responses.testing import assert_error, assert_success


        def test_create(client):
            order = assert_success(client.post("/orders/", {"sku": "A1"}), status=201)
            assert order["sku"] == "A1"


        def test_create_without_sku(client):
            assert_error(client.post("/orders/", {}), status=400, fields=["sku"])
"""

import json
from collections.abc import Iterable
from typing import Any

from drf_standardized_responses.conf import ResponseConfig, config_for


def assert_success(response: Any, *, status: int | None = None) -> Any:
    """
    Check that a response is a success in the standard format.

    Args:
        response: A response from a test client.
        status: The expected status. By default any status below 400 will do.

    Returns:
        The payload, without the body around it.

    Raises:
        AssertionError: If it is not. The message contains the body.
    """
    __tracebackhide__ = True
    body, config = _read(response, status)
    if response.status_code >= 400:
        raise AssertionError(f"Expected a success, got {_describe(response)}")
    _check_success_flag(response, body, config, expected=True)
    if config.keys["data"] not in body:
        raise AssertionError(f"There is no data in {_describe(response)}")
    return body[config.keys["data"]]


def assert_paginated(
    response: Any, *, count: int | None = None, length: int | None = None
) -> Any:
    """
    Check that a response is one page of a list.

    Args:
        response: A response from a test client.
        count: The expected number of items on all pages together.
        length: The expected number of items on this page.

    Returns:
        The items on the page.

    Raises:
        AssertionError: If it is not. The message contains the body.
    """
    __tracebackhide__ = True
    items = assert_success(response, status=200)
    body, config = _read(response, 200)
    pagination = (body.get(str(config.keys["meta"])) or {}).get("pagination")
    if pagination is None:
        raise AssertionError(f"There is no pagination in {_describe(response)}")
    if count is not None and pagination.get("count") != count:
        raise AssertionError(
            f"Expected a count of {count}, got {pagination.get('count')!r}"
        )
    if length is not None and len(items) != length:
        raise AssertionError(f"Expected {length} items on the page, got {len(items)}")
    return items


def assert_error(
    response: Any,
    *,
    status: int | None = None,
    code: str | None = None,
    fields: Iterable[str] | None = None,
) -> dict[str, Any]:
    """
    Check that a response is an error in the standard format.

    Args:
        response: A response from a test client.
        status: The expected status. By default any status from 400 will do.
        code: The expected code. The response has one with ``ERROR_CODES`` on, or
            with ``ERROR_FORMAT`` set to ``"problem"``.
        fields: The fields that must have errors, and no others.

    Returns:
        The whole body.

    Raises:
        AssertionError: If it is not. The message contains the body.
    """
    __tracebackhide__ = True
    body, config = _read(response, status)
    if response.status_code < 400:
        raise AssertionError(f"Expected an error, got {_describe(response)}")

    problem = config.error_format == "problem"
    if problem:
        if body.get("status") != response.status_code or "detail" not in body:
            raise AssertionError(f"Not problem details: {_describe(response)}")
    else:
        _check_success_flag(response, body, config, expected=False)

    if code is not None:
        actual = body.get("code" if problem else str(config.keys["code"]))
        if actual != code:
            raise AssertionError(
                f"Expected the code {code!r}, got {actual!r} in {_describe(response)}"
            )
    if fields is not None:
        errors = body.get("errors" if problem else str(config.keys["errors"]))
        actual_fields = set(errors) if isinstance(errors, dict) else set()
        if actual_fields != set(fields):
            raise AssertionError(
                f"Expected errors for {sorted(fields)}, got {sorted(actual_fields)} "
                f"in {_describe(response)}"
            )
    return body


def _read(response: Any, status: int | None) -> tuple[dict[str, Any], ResponseConfig]:
    __tracebackhide__ = True
    if status is not None and response.status_code != status:
        raise AssertionError(f"Expected status {status}, got {_describe(response)}")
    try:
        body = json.loads(response.content)
    except ValueError:
        body = None
    if not isinstance(body, dict):
        raise AssertionError(f"Expected a JSON object, got {_describe(response)}")
    context = getattr(response, "renderer_context", None) or {}
    return body, config_for(context.get("view"), context.get("request"))


def _check_success_flag(
    response: Any, body: dict[str, Any], config: ResponseConfig, *, expected: bool
) -> None:
    __tracebackhide__ = True
    key = config.keys["success"]
    if key is not None and body.get(key) is not expected:
        raise AssertionError(
            f"Expected {key!r} to be {expected}, got {_describe(response)}"
        )


def _describe(response: Any) -> str:
    text = response.content.decode(errors="replace")
    if len(text) > 1000:
        text = text[:1000] + "..."
    return f"{response.status_code}: {text or '(no body)'}"
