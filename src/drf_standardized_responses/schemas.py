"""
Describe the bodies as OpenAPI schemas.

These functions only build dictionaries, so they need no OpenAPI package. The
integration with drf-spectacular is in `drf_standardized_responses.openapi`.
"""

from typing import Any

from drf_standardized_responses.conf import ResponseConfig

Schema = dict[str, Any]

_REQUEST_ID: Schema = {
    "type": "string",
    "example": "0f8c2a5e6b7d4c1f9a3e5d7b8c6a4f20",
}


def success_schema(
    config: ResponseConfig, data: Schema, meta: Schema | None = None
) -> Schema:
    """
    Describe a success body.

    Args:
        config: The settings to use.
        data: The schema of the payload.
        meta: The schemas of the members that ``meta`` always has.

    Returns:
        The schema of the whole body.
    """
    properties, required = _start(config, success=True, example="success")
    data_key = str(config.keys["data"])
    properties[data_key] = data
    required.append(data_key)

    members = dict(meta or {})
    if config.request_id:
        members["request_id"] = _REQUEST_ID
    if members:
        meta_key = str(config.keys["meta"])
        properties[meta_key] = _object(members, list(members))
        required.append(meta_key)
    return _object(properties, required)


def error_schema(config: ResponseConfig, errors: Schema | None = None) -> Schema:
    """
    Describe an error body.

    Args:
        config: The settings to use. ``ERROR_FORMAT`` decides the kind of body.
        errors: The schema of ``errors``, if more is known than that it holds an
            object or a list.

    Returns:
        The schema of the whole body.
    """
    details = errors or {"oneOf": [_free_object(), {"type": "array", "items": {}}]}
    codes: Schema = {
        "oneOf": [_free_object(), {"type": "array", "items": {}}],
        "description": "The code of each message, in the structure of the errors.",
    }

    if config.error_format == "problem":
        members: Schema = {
            "type": {"type": "string", "format": "uri-reference"},
            "title": {"type": "string"},
            "status": {"type": "integer"},
            "detail": {"type": "string"},
            "code": {"type": "string"},
        }
        required = list(members)
        members |= {"errors": details, "error_codes": codes}
        if config.request_id:
            members["request_id"] = _REQUEST_ID
            required.append("request_id")
        return _object(members, required)

    keys = config.keys
    properties, required = _start(config, success=False, example="error")
    properties[str(keys["code"])] = {"type": "string"}
    if config.error_codes:
        required.append(str(keys["code"]))
        properties[str(keys["error_codes"])] = codes
    if config.data_in_errors:
        properties[str(keys["data"])] = {"example": config.new_empty_data()}
        required.append(str(keys["data"]))
    properties[str(keys["errors"])] = details
    if config.request_id:
        properties[str(keys["meta"])] = _object(
            {"request_id": _REQUEST_ID}, ["request_id"]
        )
        required.append(str(keys["meta"]))
    return _object(properties, required)


def _start(
    config: ResponseConfig, *, success: bool, example: str
) -> tuple[Schema, list[str]]:
    properties: Schema = {}
    if (key := config.keys["success"]) is not None:
        properties[key] = {
            "type": "boolean",
            "enum": [success],
            "example": success,
        }
    if (key := config.keys["message"]) is not None:
        properties[key] = {"type": "string", "example": str(config.message(example))}
    return properties, list(properties)


def _object(properties: Schema, required: list[str]) -> Schema:
    return {"type": "object", "properties": properties, "required": required}


def _free_object() -> Schema:
    return {"type": "object", "additionalProperties": {}}
