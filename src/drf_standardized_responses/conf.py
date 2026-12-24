"""
Read and check the ``DRF_STANDARDIZED_RESPONSES`` setting.

With no settings, responses are exactly what earlier versions produced. Every
setting below changes something only when it is set.

Example:
    ::

        DRF_STANDARDIZED_RESPONSES = {
            "KEYS": {"message": "msg"},
            "MESSAGES": {"success": "OK"},
            "UNHANDLED_EXCEPTIONS": "raise_in_debug",
        }

A view can override any setting for itself with a ``standard_responses``
attribute, or leave the standard format altogether with
``standard_responses = False``.
"""

import copy
import dataclasses
from collections.abc import Callable, Mapping
from functools import lru_cache
from types import MappingProxyType
from typing import Any, Literal, TypeAlias, TypedDict, cast

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.core.signals import setting_changed
from django.utils.functional import Promise
from django.utils.module_loading import import_string
from django.utils.translation import gettext, gettext_noop

SETTING_NAME = "DRF_STANDARDIZED_RESPONSES"

DEFAULT_KEYS: Mapping[str, str | None] = MappingProxyType(
    {
        "success": "success",
        "message": "message",
        "data": "data",
        "meta": "meta",
        "errors": "errors",
        "code": "code",
        "error_codes": "error_codes",
    }
)

#: Keys that may be set to ``None``, which leaves them out of every body.
OPTIONAL_KEYS = frozenset({"success", "message"})

DEFAULT_MESSAGES: Mapping[str, str | Promise] = MappingProxyType(
    {
        "success": gettext_noop("Operation successful"),
        "error": gettext_noop("An error occurred"),
        "validation_error": gettext_noop("Validation failed"),
        "request_failed": gettext_noop("Request failed"),
        "server_error": gettext_noop("Internal server error"),
    }
)

ErrorFormat: TypeAlias = Literal["envelope", "problem"]
UnhandledExceptions: TypeAlias = Literal["respond", "raise", "raise_in_debug"]


class ResponseSettings(TypedDict, total=False):
    """
    The type of the ``DRF_STANDARDIZED_RESPONSES`` setting.

    Annotate the setting with it to have a type checker check names and values.
    `ResponseConfig` describes each one.
    """

    ENABLED: bool
    SELECTOR: "str | Selector | None"
    KEYS: Mapping[str, str | None]
    MESSAGES: Mapping[str, str | Promise]
    TRANSLATE_MESSAGES: bool
    EMPTY_DATA: Any
    DATA_IN_ERRORS: bool
    STRICT_ENVELOPE_DETECTION: bool
    EXPOSE_HTTP404_MESSAGE: bool
    UNHANDLED_EXCEPTIONS: UnhandledExceptions
    ERROR_CODES: bool
    ERROR_FORMAT: ErrorFormat
    PROBLEM_TYPE_URI: str
    REQUEST_ID: bool
    REQUEST_ID_HEADER: str


#: What a view's ``standard_responses`` attribute, or a selector, may say.
#: ``None`` means "no opinion".
Override: TypeAlias = bool | ResponseSettings | None

#: Called with the view and the request, either of which can be ``None``.
Selector: TypeAlias = Callable[[Any, Any], Override]


@dataclasses.dataclass(frozen=True)
class ResponseConfig:
    """
    The settings that apply to one response.

    Get one from `get_config` or `config_for`; do not create it directly.

    Attributes:
        enabled: Whether to use the standard format (``ENABLED``). Set it to
            ``False`` to adopt the format one view at a time.
        selector: Decides per request (``SELECTOR``). See `config_for`.
        keys: The name of each field in the body (``KEYS``).
        messages: The default messages (``MESSAGES``).
        translate_messages: Whether to translate the default messages into the
            active language (``TRANSLATE_MESSAGES``).
        empty_data: What ``data`` holds when there is none (``EMPTY_DATA``).
        data_in_errors: Whether an error body has ``data`` (``DATA_IN_ERRORS``).
        strict_envelope_detection: Whether only bodies built by
            `StandardResponse` count as finished
            (``STRICT_ENVELOPE_DETECTION``). Otherwise so does any dict with both
            ``success`` and ``message``.
        expose_http404_message: Whether the text of an ``Http404`` reaches the
            client (``EXPOSE_HTTP404_MESSAGE``). ``get_object_or_404`` puts the
            name of the model there.
        unhandled_exceptions: What to do with an exception DRF does not know
            (``UNHANDLED_EXCEPTIONS``): ``"respond"`` with a generic 500,
            ``"raise"`` it so that Django handles it, or ``"raise_in_debug"`` to
            see Django's debug page while ``DEBUG`` is on.
        error_codes: Whether errors carry codes for programs (``ERROR_CODES``).
        error_format: ``"envelope"``, or ``"problem"`` for RFC 9457 problem
            details (``ERROR_FORMAT``).
        problem_type_uri: The ``type`` of a problem (``PROBLEM_TYPE_URI``).
            ``{code}`` in it stands for the error's code.
        request_id: Whether a body has the id of the request (``REQUEST_ID``).
        request_id_header: The header that carries the id
            (``REQUEST_ID_HEADER``).
    """

    enabled: bool = True
    selector: Selector | None = None
    # Factories, because Python 3.11 takes a mapping proxy for a mutable default.
    keys: Mapping[str, str | None] = dataclasses.field(
        default_factory=lambda: DEFAULT_KEYS
    )
    messages: Mapping[str, str | Promise] = dataclasses.field(
        default_factory=lambda: DEFAULT_MESSAGES
    )
    translate_messages: bool = False
    empty_data: Any = dataclasses.field(default_factory=dict)
    data_in_errors: bool = True
    strict_envelope_detection: bool = False
    expose_http404_message: bool = True
    unhandled_exceptions: UnhandledExceptions = "respond"
    error_codes: bool = False
    error_format: ErrorFormat = "envelope"
    problem_type_uri: str = "about:blank"
    request_id: bool = False
    request_id_header: str = "X-Request-ID"

    @property
    def wants_codes(self) -> bool:
        """Whether an error body needs a code even if nobody named one."""
        return self.error_codes or self.error_format == "problem"

    def message(self, name: str) -> str | Promise:
        """
        Return a default message, translated if that is enabled.

        Args:
            name: A key of ``MESSAGES``, such as ``"success"``.

        Returns:
            The message.
        """
        message = self.messages[name]
        # gettext("") returns the header of the catalogue.
        if self.translate_messages and message and isinstance(message, str):
            return gettext(message)
        return message

    def new_empty_data(self) -> Any:
        """Return the value for missing data, as a copy that is safe to modify."""
        return copy.copy(self.empty_data)


def _check_names(kind: str, given: Mapping[str, Any], known: Mapping[str, Any]) -> None:
    unknown = [name for name in given if name not in known]
    if unknown:
        raise ImproperlyConfigured(
            f"{kind}: unknown name {unknown[0]!r}. "
            f"The names are: {', '.join(sorted(known))}."
        )


def _parse_bool(kind: str, value: Any, _base: ResponseConfig) -> bool:
    if not isinstance(value, bool):
        raise ImproperlyConfigured(f"{kind} must be True or False, not {value!r}.")
    return value


def _parse_selector(kind: str, value: Any, _base: ResponseConfig) -> Selector | None:
    if isinstance(value, str):
        try:
            value = import_string(value)
        except ImportError as exc:
            raise ImproperlyConfigured(f"{kind}: {exc}") from exc
    if value is not None and not callable(value):
        raise ImproperlyConfigured(
            f"{kind} must be a callable or the import path of one, not {value!r}."
        )
    return cast("Selector | None", value)


def _parse_keys(
    kind: str, value: Any, base: ResponseConfig
) -> Mapping[str, str | None]:
    if not isinstance(value, Mapping):
        raise ImproperlyConfigured(f"{kind} must be a dict, not {value!r}.")
    _check_names(kind, value, DEFAULT_KEYS)
    for name, key in value.items():
        if not (isinstance(key, str) or (key is None and name in OPTIONAL_KEYS)):
            raise ImproperlyConfigured(f"{kind}[{name!r}] cannot be {key!r}.")
    keys = {**base.keys, **value}
    used = [key for key in keys.values() if key is not None]
    if len(set(used)) != len(used):
        raise ImproperlyConfigured(f"{kind}: two fields have the same key.")
    return keys


def _parse_messages(
    kind: str, value: Any, base: ResponseConfig
) -> Mapping[str, str | Promise]:
    if not isinstance(value, Mapping):
        raise ImproperlyConfigured(f"{kind} must be a dict, not {value!r}.")
    _check_names(kind, value, DEFAULT_MESSAGES)
    for name, message in value.items():
        if not isinstance(message, (str, Promise)):
            raise ImproperlyConfigured(f"{kind}[{name!r}] must be text.")
    return {**base.messages, **value}


def _one_of(*choices: str) -> Callable[[str, Any, ResponseConfig], str]:
    def parse(kind: str, value: Any, _base: ResponseConfig) -> str:
        if value not in choices:
            raise ImproperlyConfigured(
                f"{kind} must be one of {', '.join(choices)}, not {value!r}."
            )
        return cast("str", value)

    return parse


def _parse_str(kind: str, value: Any, _base: ResponseConfig) -> str:
    if not isinstance(value, str) or not value:
        raise ImproperlyConfigured(f"{kind} must be text, not {value!r}.")
    return value


_PARSERS: Mapping[str, Callable[[str, Any, ResponseConfig], Any]] = {
    "ENABLED": _parse_bool,
    "SELECTOR": _parse_selector,
    "KEYS": _parse_keys,
    "MESSAGES": _parse_messages,
    "TRANSLATE_MESSAGES": _parse_bool,
    "EMPTY_DATA": lambda _kind, value, _base: value,
    "DATA_IN_ERRORS": _parse_bool,
    "STRICT_ENVELOPE_DETECTION": _parse_bool,
    "EXPOSE_HTTP404_MESSAGE": _parse_bool,
    "UNHANDLED_EXCEPTIONS": _one_of("respond", "raise", "raise_in_debug"),
    "ERROR_CODES": _parse_bool,
    "ERROR_FORMAT": _one_of("envelope", "problem"),
    "PROBLEM_TYPE_URI": _parse_str,
    "REQUEST_ID": _parse_bool,
    "REQUEST_ID_HEADER": _parse_str,
}


def _apply(base: ResponseConfig, given: Any, source: str) -> ResponseConfig:
    """Return ``base`` with the settings in ``given``, after checking them."""
    if not isinstance(given, Mapping):
        raise ImproperlyConfigured(f"{source} must be a dict, not {given!r}.")
    _check_names(source, given, _PARSERS)
    changes = {
        name.lower(): _PARSERS[name](f"{source}[{name!r}]", value, base)
        for name, value in given.items()
    }
    return dataclasses.replace(base, **changes)


@lru_cache(maxsize=1)
def get_config() -> ResponseConfig:
    """
    Return the project's settings.

    The result is cached. `django.test.override_settings` clears the cache.

    Returns:
        The defaults with ``DRF_STANDARDIZED_RESPONSES`` applied.

    Raises:
        ImproperlyConfigured: If a name or value in the setting is wrong.
    """
    return _apply(ResponseConfig(), getattr(settings, SETTING_NAME, {}), SETTING_NAME)


def config_for(view: Any = None, request: Any = None) -> ResponseConfig:
    """
    Return the settings for a response of one view.

    The first of these that has an opinion decides:

    1. the view's ``standard_responses`` attribute
    2. the ``SELECTOR`` function, called with the view and the request
    3. the project's settings

    ``True`` and ``False`` turn the standard format on and off. A dict turns it on
    and overrides the project's settings; ``KEYS`` and ``MESSAGES`` are merged.

    Args:
        view: The view instance, if there is one.
        request: The DRF request, if there is one.

    Returns:
        The settings to use.

    Raises:
        ImproperlyConfigured: If a name or value in an override is wrong.
    """
    config = get_config()
    # Any, because nothing guarantees that a project returned a valid Override.
    override: Any = getattr(view, "standard_responses", None)
    source = "standard_responses"

    if override is None and config.selector is not None:
        override = config.selector(view, request)
        source = f"{SETTING_NAME}['SELECTOR'] result"

    if override is None:
        return config
    if isinstance(override, bool):
        return dataclasses.replace(config, enabled=override)
    if isinstance(override, Mapping) and "SELECTOR" in override:
        raise ImproperlyConfigured(f"{source} cannot contain 'SELECTOR'.")
    return _apply(dataclasses.replace(config, enabled=True), override, source)


def _clear_cache(*, setting: str, **_kwargs: Any) -> None:
    if setting == SETTING_NAME:
        get_config.cache_clear()


setting_changed.connect(_clear_cache)
