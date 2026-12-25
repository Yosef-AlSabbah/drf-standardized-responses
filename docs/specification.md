# Specification

Version 1.0

This page describes the response format without reference to Django, so that a server written
with any framework can send it and a client can read it. **Must**, **should** and **may** have
their meaning from [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119).

[`response.schema.json`](response.schema.json) is the same as a JSON Schema, for use in tests.

## 1. HTTP

1. The HTTP status says whether the request succeeded. A server must not send an error with a
   status below 400.
2. The body is a JSON object with the content type `application/json`, encoded as UTF-8.
3. A response with status 1xx, 204, 205 or 304 must not have a body. A client must not try to
   parse one.
4. Headers keep their usual meaning. In particular, a 401 has `WWW-Authenticate`, and a 429
   should have `Retry-After`.
5. This format covers JSON responses. Files, HTML pages and streams are sent as they are.

## 2. Fields

| Field | Type | Success | Error |
| --- | --- | --- | --- |
| `success` | boolean | must be `true` | must be `false` |
| `message` | string | must | must |
| `data` | any | must | should be `{}` |
| `meta` | object | may | may |
| `code` | string | must not | should |
| `errors` | object or array | must not | may |
| `error_codes` | object or array | must not | may |

- **`success`** is `true` if the status is below 400.
- **`message`** is a sentence for people. It may be translated and may change at any time. A
  client must not compare it with anything.
- **`data`** is the payload: an object, an array, a string, a number, a boolean or `null`. If the
  operation has no result, it is `{}`.
- **`meta`** is information about the payload or the request. Section 5 and section 6 define two
  members, and a server may add others. The field is left out when it is empty.

The order of fields has no meaning. A client must ignore fields it does not know, here and in
`meta`, so that new ones can be added.

```json
{
  "success": true,
  "message": "Operation successful",
  "data": {"id": 7, "name": "Olive oil"}
}
```

## 3. Errors

`errors` says what is wrong in detail, usually with the input. It is left out if there is
nothing to add to the message.

- For input with fields, it is an object. Each key is the name of a field and each value is an
  array of messages.
- A message about the input as a whole goes under the key `non_field_errors`.
- For a nested object, the value is an object of the same kind.
- For a list of objects, the value is an array with one entry per item, where `{}` marks an item
  without errors, or an object with the index of each wrong item as key.
- If no field is involved, it may be an array of messages.

```json
{
  "success": false,
  "message": "Validation failed",
  "code": "validation_error",
  "data": {},
  "errors": {
    "email": ["Enter a valid email address."],
    "address": {"city": ["This field is required."]},
    "non_field_errors": ["The dates overlap."]
  },
  "error_codes": {
    "email": ["invalid"],
    "address": {"city": ["required"]},
    "non_field_errors": ["overlap"]
  }
}
```

A server must not reveal internal details in an error: no traceback, no query, no path, and
nothing about an unexpected exception. For that, it sends status 500 with a general message, and
records the cause in its own log.

## 4. Codes

A code tells a program what happened. It consists of letters, digits, `_`, `-` and `.`, and
should be lower case with underscores. Once published, a code keeps its meaning.

**`code`** describes the response as a whole. These are defined:

| Code | Usual status | Meaning |
| --- | --- | --- |
| `validation_error` | 400 | The input is wrong; see `errors` |
| `bad_request` | 400 | The request is wrong in another way |
| `parse_error` | 400 | The body is malformed |
| `not_authenticated` | 401 | There are no credentials |
| `authentication_failed` | 401 | The credentials are wrong |
| `payment_required` | 402 | Payment is needed |
| `permission_denied` | 403 | The client may not do this |
| `not_found` | 404 | There is no such thing |
| `method_not_allowed` | 405 | The URL does not support this method |
| `not_acceptable` | 406 | The server cannot send the format asked for |
| `conflict` | 409 | The state of the resource does not allow this |
| `gone` | 410 | The thing no longer exists |
| `precondition_failed` | 412 | A condition of the request is not met |
| `content_too_large` | 413 | The body is too large |
| `unsupported_media_type` | 415 | The server cannot read the format sent |
| `unprocessable_content` | 422 | The request is well formed but cannot be carried out |
| `throttled` | 429 | There were too many requests |
| `server_error` | 500 | Something failed unexpectedly |
| `bad_gateway` | 502 | Another server gave a wrong answer |
| `service_unavailable` | 503 | The service is down for a while |
| `gateway_timeout` | 504 | Another server did not answer in time |
| `error` | any | None of the above |

An application may define its own, such as `out_of_stock`. A client that does not know a code
should go by the HTTP status. A server where nobody can authenticate by a header may use 403 with
the two authentication codes.

**`error_codes`** has the same structure as `errors`, with a code in place of each message. It
requires `errors` and `code`. Common codes are `required`, `null`, `blank`, `invalid`,
`max_length`, `min_length`, `max_value`, `min_value`, `invalid_choice`, `does_not_exist` and
`unique`.

## 5. Pagination

A page of a list has the items in `data`, as an array, and the position in `meta.pagination`:

| Member | Type | Numbered pages | Limit and offset | Cursor |
| --- | --- | --- | --- | --- |
| `next` | string or null | must | must | must |
| `previous` | string or null | must | must | must |
| `count` | integer, items on all pages | must | must | |
| `current_page` | integer, from 1 | must | | |
| `total_pages` | integer, at least 1 | must | | |
| `page_size` | integer, most items on a page | must | | must |
| `limit` | integer, most items on a page | | must | |
| `offset` | integer, from 0 | | must | |

`next` and `previous` are absolute URLs, or `null` where there is no such page. They keep the
other parameters of the request. A client should follow them rather than build its own.

The request parameters are `page` and `page_size`, `limit` and `offset`, or `cursor` and
`page_size`. A server should limit the size a client can ask for. Asking for a page beyond the
last one gives a 404.

```json
{
  "success": true,
  "message": "Operation successful",
  "data": [{"id": 11}, {"id": 12}],
  "meta": {
    "pagination": {
      "next": "https://api.example.com/items/?page=3&page_size=2",
      "previous": "https://api.example.com/items/?page_size=2",
      "count": 25,
      "current_page": 2,
      "total_pages": 13,
      "page_size": 2
    }
  }
}
```

## 6. Request ids

A server may identify each request by `meta.request_id`, in successes and errors alike. If it does,
it should send the same value in the `X-Request-ID` header and write it in its log.

A server may take the id from the `X-Request-ID` header of the request. As anyone can send that, it
must accept only short values without control characters. The reference implementation allows 1 to
128 characters from letters, digits and `. _ : / + = -`.

## 7. Conformance

A server conforms if it follows sections 1 to 3 and, for each part it uses, sections 4 to 6.

Sending `code` is a "should", because the first versions of the reference implementation did not
have it. A new server should always send it.

To check a server, validate its responses against
[`response.schema.json`](response.schema.json). Two rules cannot be expressed there: that `success`
agrees with the HTTP status, and that a response without a body has none.

## 8. The reference implementation

`drf-standardized-responses` produces this format with its default settings, and codes with
[`ERROR_CODES`](settings.md#error_codes). Some of its settings leave the format on purpose:
`KEYS`, `EMPTY_DATA`, and `ERROR_FORMAT` with problem details.

Dictionaries that a view builds by hand with `success` and `message` keys are also sent as they
are, unless [`STRICT_ENVELOPE_DETECTION`](settings.md#strict_envelope_detection) is on. Such a body
conforms only if the view makes it so.

## Changes to this page

New optional fields and codes raise the second number of the version. A change that could break a
client raises the first.
