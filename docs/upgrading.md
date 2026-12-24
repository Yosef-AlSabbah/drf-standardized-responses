# Upgrading from 0.1

Install the new version. You do not have to change any settings or code.

## Requirements

Python 3.10, Django 4.2 and DRF 3.15 are the oldest supported versions. On an older
Python, `pip` keeps installing 0.1.4. If you have to stay on an older Django or DRF, pin
`drf-standardized-responses<0.2`; otherwise `pip` may upgrade Django to meet the requirement.

## What changes without you doing anything

These were bugs. If your client worked around one of them, look here first.

| Situation | 0.1.4 | 0.2.0 |
| --- | --- | --- |
| Status 1xx, 204, 205 or 304 | A body, which HTTP forbids | No body |
| A view returns a list with an error status | `message` is the list as Python text, such as `"['a', 'b']"` | `message` is `"An error occurred"`, and `errors` is the list |
| `raise Http404` without a text | `message` is empty | `message` is `"Not found."` |
| 401 and 429 | No `WWW-Authenticate` and `Retry-After` headers | The headers DRF sets |
| Django refuses a request inside a view, for example for its size | 500, `"Internal server error"` | 400, `"Request failed"`, as in any Django view |
| An unexpected exception with `ATOMIC_REQUESTS` | What the view had written is **kept** | It is rolled back |
| An unexpected exception | Error trackers may not hear of it | They do |

All other JSON is the same, byte for byte. The tests in `tests/compat` make sure of it.

## In your tests

Django's test client now raises an unexpected exception instead of returning the 500, as it does
for any Django view. A test that looks at the response needs this:

```python
client = APIClient(raise_request_exception=False)
```

## In your code

- `standardized_exception_handler` can now return `None`: for views that opted out, and with
  `UNHANDLED_EXCEPTIONS`. If you call it from a handler of your own and use one of those, handle
  that case as DRF's documentation describes.
- Generated OpenAPI schemas now describe `StandardPagination` as it is.

## Worth turning on

The defaults protect existing clients. If yours allow it, look at the
[recommended settings](settings.md#recommended-for-a-new-project).

`ERROR_CODES` and `REQUEST_ID` only add fields, so they are safe for any client that ignores fields
it does not know.
