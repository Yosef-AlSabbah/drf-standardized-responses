# drf-standardized-responses

[![PyPI](https://img.shields.io/pypi/v/drf-standardized-responses.svg)](https://pypi.org/project/drf-standardized-responses/)
[![Python versions](https://img.shields.io/pypi/pyversions/drf-standardized-responses.svg)](https://pypi.org/project/drf-standardized-responses/)
[![CI](https://github.com/Yosef-AlSabbah/drf-standardized-responses/actions/workflows/ci-cd.yml/badge.svg?branch=master)](https://github.com/Yosef-AlSabbah/drf-standardized-responses/actions/workflows/ci-cd.yml)
[![Licence: BSD-3-Clause](https://img.shields.io/badge/licence-BSD--3--Clause-blue.svg)](https://github.com/Yosef-AlSabbah/drf-standardized-responses/blob/master/LICENSE)

One consistent JSON format for every Django REST Framework response. Your views stay as they are.

**Before**, a client has to handle four shapes:

```text
GET  /products/7/     {"id": 7, "name": "Olive oil"}
GET  /products/       {"count": 25, "next": "...", "previous": null, "results": [...]}
POST /products/       {"name": ["This field is required."]}
GET  /products/999/   {"detail": "No Product matches the given query."}
```

**After**, there is one:

```json
{
  "success": true,
  "message": "Operation successful",
  "data": {"id": 7, "name": "Olive oil"}
}
```

```json
{
  "success": true,
  "message": "Operation successful",
  "data": [{"id": 7, "name": "Olive oil"}],
  "meta": {
    "pagination": {
      "next": "https://api.example.com/products/?page=2",
      "previous": null,
      "count": 25,
      "current_page": 1,
      "total_pages": 3,
      "page_size": 10
    }
  }
}
```

```json
{
  "success": false,
  "message": "Validation failed",
  "data": {},
  "errors": {"name": ["This field is required."]}
}
```

## Install

```bash
pip install drf-standardized-responses
```

Add this to your Django settings:

```python
REST_FRAMEWORK = {
    "DEFAULT_RENDERER_CLASSES": [
        "drf_standardized_responses.renderers.StandardResponseRenderer",
        "rest_framework.renderers.BrowsableAPIRenderer",  # optional
    ],
    "EXCEPTION_HANDLER": "drf_standardized_responses.exceptions.standardized_exception_handler",
    "DEFAULT_PAGINATION_CLASS": "drf_standardized_responses.pagination.StandardPagination",
}
```

That is all. For a new API, add the
[recommended settings](https://github.com/Yosef-AlSabbah/drf-standardized-responses/blob/master/docs/settings.md#recommended-for-a-new-project)
too.

To choose the message, use the helper in a view:

```python
from drf_standardized_responses.responses import StandardResponse

return StandardResponse.success(data, message="Order placed", status_code=201)
return StandardResponse.error("Out of stock.", code="out_of_stock", status_code=409)
```

## Made for existing and large projects

- **Adopt it step by step.** Turn it on or off for one view, one app or one API version.
- **Errors stay visible.** An unexpected exception gives the client a plain 500, and still reaches
  your log, your error tracker and the database transaction.
- **Codes for programs.** Optional stable codes, so that clients do not compare messages.
- **Documentation that matches.** With drf-spectacular, the OpenAPI schema describes the real
  responses. Tests check one against the other.
- **Standards.** Optional [RFC 9457](https://www.rfc-editor.org/rfc/rfc9457) problem details for
  errors.
- **Request ids** in bodies, headers and logs.
- **Small.** It needs only Django and DRF, is typed in strict mode, and adds a few microseconds to a
  response.

## Settings

All are optional. Without them, responses are the same as in version 0.1.

| Setting | Default | |
| --- | --- | --- |
| `ENABLED` | `True` | Turn the format off until a view opts in |
| `SELECTOR` | `None` | A function that decides per request |
| `KEYS` | | Rename the fields |
| `MESSAGES` | | Change the default messages |
| `TRANSLATE_MESSAGES` | `False` | Translate them; Arabic is included |
| `EMPTY_DATA` | `{}` | What `data` holds when there is none |
| `DATA_IN_ERRORS` | `True` | Keep the empty `data` in errors |
| `STRICT_ENVELOPE_DETECTION` | `False` | Wrap payloads that only look like a finished body |
| `EXPOSE_HTTP404_MESSAGE` | `True` | Send the text of an `Http404`, which can name a model |
| `UNHANDLED_EXCEPTIONS` | `"respond"` | Or let Django handle them, always or in debug mode |
| `ERROR_CODES` | `False` | Add codes to errors |
| `ERROR_FORMAT` | `"envelope"` | Or `"problem"` for RFC 9457 |
| `PROBLEM_TYPE_URI` | `"about:blank"` | The `type` of a problem |
| `REQUEST_ID` | `False` | Add the id of the request |
| `REQUEST_ID_HEADER` | `"X-Request-ID"` | The header that carries it |

```python
DRF_STANDARDIZED_RESPONSES = {"ERROR_CODES": True}
```

[All settings in detail](https://github.com/Yosef-AlSabbah/drf-standardized-responses/blob/master/docs/settings.md)

## Do you need this?

You can do it by hand. A renderer that wraps data takes ten lines, and if you have one API, one
format and a few views, that may be all you need. You will not have another dependency.

The work is in the rest: responses without a body, headers on errors, transactions and error trackers
when an exception is swallowed, views that need to opt out, pagination, and API documentation that no
longer matches. This package does those, and tests them on each supported version.

Consider something else if

- your clients expect [JSON:API](https://jsonapi.org/): use
  [django-rest-framework-json-api](https://django-rest-framework-json-api.readthedocs.io/)
- you want only errors to be consistent, with successful responses as DRF sends them:
  [drf-standardized-errors](https://github.com/ghazi-git/drf-standardized-errors) does that
- your clients are happy with HTTP statuses and DRF's own formats: then you need nothing

## Compatibility

Python 3.10 to 3.15, Django 4.2 to 6.1, DRF 3.15 to 3.18.
[Details, the public API and the deprecation policy](https://github.com/Yosef-AlSabbah/drf-standardized-responses/blob/master/docs/compatibility.md)

**Upgrading from 0.1:** no settings or code need to change. A few responses that were wrong are now
right; [see which](https://github.com/Yosef-AlSabbah/drf-standardized-responses/blob/master/docs/upgrading.md).

## Documentation

- [Settings](https://github.com/Yosef-AlSabbah/drf-standardized-responses/blob/master/docs/settings.md)
- [Errors, codes and problem details](https://github.com/Yosef-AlSabbah/drf-standardized-responses/blob/master/docs/errors.md)
- [Pagination](https://github.com/Yosef-AlSabbah/drf-standardized-responses/blob/master/docs/pagination.md)
- [Request ids](https://github.com/Yosef-AlSabbah/drf-standardized-responses/blob/master/docs/request-ids.md)
- [OpenAPI](https://github.com/Yosef-AlSabbah/drf-standardized-responses/blob/master/docs/openapi.md)
- [Testing your API](https://github.com/Yosef-AlSabbah/drf-standardized-responses/blob/master/docs/testing.md)
- [Performance](https://github.com/Yosef-AlSabbah/drf-standardized-responses/blob/master/docs/performance.md)
- [Specification of the format](https://github.com/Yosef-AlSabbah/drf-standardized-responses/blob/master/docs/specification.md), for clients and for other frameworks
- [Roadmap](https://github.com/Yosef-AlSabbah/drf-standardized-responses/blob/master/docs/roadmap.md)
- [Example project](https://github.com/Yosef-AlSabbah/drf-standardized-responses/tree/master/example)

## Contributing

Contributions are welcome. Start with the
[contributing guide](https://github.com/Yosef-AlSabbah/drf-standardized-responses/blob/master/CONTRIBUTING.md).
For help, see [support](https://github.com/Yosef-AlSabbah/drf-standardized-responses/blob/master/SUPPORT.md);
for a vulnerability, the
[security policy](https://github.com/Yosef-AlSabbah/drf-standardized-responses/blob/master/SECURITY.md).

## Licence

[BSD-3-Clause](https://github.com/Yosef-AlSabbah/drf-standardized-responses/blob/master/LICENSE),
by Yousef M. Y. Al Sabbah.
