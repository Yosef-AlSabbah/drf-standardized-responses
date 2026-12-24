"""The documentation has to keep up with the code."""

from pathlib import Path

import pytest

from drf_standardized_responses.codes import STATUS_CODES
from drf_standardized_responses.conf import (
    DEFAULT_KEYS,
    DEFAULT_MESSAGES,
    ResponseSettings,
)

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
