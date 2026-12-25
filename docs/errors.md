# Errors

Set `standardized_exception_handler` as DRF's `EXCEPTION_HANDLER`, and every exception a view
raises becomes a response in the standard format.

| Raised | Status | `message` | `errors` |
| --- | --- | --- | --- |
| `ValidationError` | 400 | `Validation failed` | the details |
| `NotFound`, `PermissionDenied` and other DRF exceptions | theirs | their text | |
| A DRF exception with structured details | its status | `Request failed` | the details |
| Django's `Http404` | 404 | its text, see [`EXPOSE_HTTP404_MESSAGE`](settings.md#expose_http404_message) | |
| Django's `PermissionDenied` | 403 | `Request failed` | |
| A request Django refuses, such as one over `DATA_UPLOAD_MAX_MEMORY_SIZE` | 400 | `Request failed` | |
| Anything else | 500 | `Internal server error` | |

Headers that DRF sets, such as `WWW-Authenticate` and `Retry-After`, are kept.

## Unexpected exceptions

The client learns nothing about the cause. You do:

- the traceback goes to the `drf_standardized_responses.exceptions` logger
- Django's `got_request_exception` signal is sent, which is how Sentry and other error
  trackers hear of it
- an `ATOMIC_REQUESTS` transaction is rolled back

To get Django's debug page while you develop, set
[`UNHANDLED_EXCEPTIONS`](settings.md#unhandled_exceptions) to `"raise_in_debug"`.

In tests, Django's client raises such an exception instead of returning the 500, as it does
for any Django view. To check the response, use `APIClient(raise_request_exception=False)`.

This holds for asynchronous views too, such as those of
[adrf](https://github.com/em1208/adrf).

## Codes

Messages are for people. They get reworded and translated, so a client that compares them
breaks sooner or later. Set [`ERROR_CODES`](settings.md#error_codes) to `True` to send codes
as well.

`code` says what kind of error it is:

| Source | Code |
| --- | --- |
| `ValidationError`, or `serializer.errors` returned with status 400 | `validation_error` |
| A DRF exception | its own code: `not_found`, `not_authenticated`, `throttled` ... |
| Your exception | the `code` you raise it with, or its `default_code` |
| An error status returned by a view | by status, for example 409 gives `conflict` |
| A request Django refuses | `bad_request` |
| An unexpected exception | `server_error` |

The codes by status are:

| Status | Code | Status | Code |
| --- | --- | --- | --- |
| 400 | `bad_request` | 412 | `precondition_failed` |
| 401 | `not_authenticated` | 413 | `content_too_large` |
| 402 | `payment_required` | 415 | `unsupported_media_type` |
| 403 | `permission_denied` | 422 | `unprocessable_content` |
| 404 | `not_found` | 429 | `throttled` |
| 405 | `method_not_allowed` | 500 | `server_error` |
| 406 | `not_acceptable` | 502 | `bad_gateway` |
| 409 | `conflict` | 503 | `service_unavailable` |
| 410 | `gone` | 504 | `gateway_timeout` |

Any other error status gives `error`.

`error_codes` has the structure of `errors`, with the code of each message, such as
`required` or `max_length`. It is left out if `errors` holds something without codes, such as
plain strings returned by a view.

### Your own codes

Raise an exception:

```python
class OutOfStock(APIException):
    status_code = 409
    default_detail = "This item is out of stock."
    default_code = "out_of_stock"
```

or return a response:

```python
return StandardResponse.error(
    "This item is out of stock.", code="out_of_stock", status_code=409
)
```

A code you name in `StandardResponse.error` is sent even if `ERROR_CODES` is off.

## Problem details

With `"ERROR_FORMAT": "problem"`, errors follow
[RFC 9457](https://www.rfc-editor.org/rfc/rfc9457), a standard that many API clients and
gateways understand:

```http
HTTP/1.1 400 Bad Request
Content-Type: application/problem+json
```

```json
{
  "type": "about:blank",
  "title": "Bad Request",
  "status": 400,
  "detail": "Validation failed",
  "code": "validation_error",
  "errors": {"email": ["Enter a valid email address."]},
  "error_codes": {"email": ["invalid"]}
}
```

- `code`, `errors` and `error_codes` are extension members, which the standard allows.
- `KEYS` and `DATA_IN_ERRORS` do not apply, because the standard fixes the names.
- `StandardResponseRenderer` sets the content type. Another renderer sends the same body with
  its own content type.
- Successful responses keep the envelope.

To change over gradually, use `standard_responses = {"ERROR_FORMAT": "problem"}` on a view, or a
[`SELECTOR`](settings.md#selector) for a new API version.

## Errors outside DRF

An unknown URL never reaches a DRF view, so Django answers it with an HTML page. To answer in
the standard format, add this to your root URLconf:

```python
handler400 = "drf_standardized_responses.views.bad_request"
handler403 = "drf_standardized_responses.views.permission_denied"
handler404 = "drf_standardized_responses.views.page_not_found"
handler500 = "drf_standardized_responses.views.server_error"
```

Django uses them only when `DEBUG` is off.

If the project also has HTML pages, use a `SELECTOR` so that those keep Django's error pages:

```python
def api_only(view, request):
    return request is None or request.path.startswith("/api/")
```
