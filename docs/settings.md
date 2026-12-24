# Settings

Everything goes in one dictionary in your Django settings. All of it is optional: with no
settings, responses are exactly what earlier versions of this package produced.

```python
from drf_standardized_responses.conf import ResponseSettings

DRF_STANDARDIZED_RESPONSES: ResponseSettings = {
    "UNHANDLED_EXCEPTIONS": "raise_in_debug",
    "EXPOSE_HTTP404_MESSAGE": False,
}
```

The annotation is optional. With it, a type checker or an editor finds a misspelt name.

A wrong name or value raises `ImproperlyConfigured`. If you list
`drf_standardized_responses` in `INSTALLED_APPS`, `manage.py check` finds it before the first
request does.

## Recommended for a new project

The defaults protect existing users, so they are not always the best choice for a new API.
If yours has no clients yet, start with this:

```python
DRF_STANDARDIZED_RESPONSES = {
    # Wrap a payload even if it happens to have "success" and "message" keys.
    "STRICT_ENVELOPE_DETECTION": True,
    # Do not send model names to clients.
    "EXPOSE_HTTP404_MESSAGE": False,
    # See Django's debug page during development.
    "UNHANDLED_EXCEPTIONS": "raise_in_debug",
    # Give clients something more stable than a message to check.
    "ERROR_CODES": True,
}
```

## Choosing where the format applies

You can adopt the format one view, app or API version at a time. The first of these that has
an opinion decides:

1. the view's `standard_responses` attribute
2. the `SELECTOR` function
3. `ENABLED`

### On a view

```python
class ExportView(APIView):
    standard_responses = False  # plain DRF responses


class OrderView(APIView):
    standard_responses = {"MESSAGES": {"success": "Order found"}}  # other settings
```

`False` gives you DRF's own output, errors and pagination included. `True` turns the format
on. A dictionary turns it on and overrides settings for this view; `KEYS` and `MESSAGES` are
merged with the project's.

For one action of a viewset, give the class the attribute and set it on the action:

```python
class ProductViewSet(ModelViewSet):
    standard_responses = None  # DRF accepts only attributes the class has

    @action(detail=False, standard_responses=False)
    def export(self, request): ...
```

For a function-based view, use the decorator, above `@api_view`:

```python
from drf_standardized_responses.decorators import standard_responses


@standard_responses(False)
@api_view(["GET"])
def health(request):
    return Response({"status": "ok"})
```

If a view overrides settings and also calls `StandardResponse`, pass the view so that the
helper sees them: `StandardResponse.success(data, view=self)`.

### `ENABLED`

Default: `True`. Set it to `False` to leave every view alone until it opts in.

### `SELECTOR`

Default: `None`. A function, or the import path of one, that decides for each request. It
returns `True`, `False`, a dictionary of overrides, or `None` for no opinion.

```python
# myproject/api.py
def only_version_2(view, request):
    if request is None:
        return None
    return request.path.startswith("/api/v2/")
```

```python
DRF_STANDARDIZED_RESPONSES = {"SELECTOR": "myproject.api.only_version_2"}
```

It can be called more than once for one request, so keep it fast and free of side effects.
It is also called for errors that happen early, before DRF has set `request.version` or
`request.user`. The path is always there; for the version, use
`getattr(request, "version", None)`.

## The body

### `KEYS`

The name of each field. Give only the ones you want to change.

```python
"KEYS": {
    "success": "success",
    "message": "message",
    "data": "data",
    "meta": "meta",
    "errors": "errors",
    "code": "code",
    "error_codes": "error_codes",
}
```

`success` and `message` can be `None`, which leaves them out.

### `MESSAGES`

The messages used when a view gives none. The texts may be lazy translations.

| Name | Default | Used for |
| --- | --- | --- |
| `success` | `Operation successful` | a success |
| `error` | `An error occurred` | an error status returned by a view |
| `validation_error` | `Validation failed` | a `ValidationError` |
| `request_failed` | `Request failed` | another exception with structured details, or with none |
| `server_error` | `Internal server error` | an unexpected exception |

### `TRANSLATE_MESSAGES`

Default: `False`. Set it to `True` to translate the messages into the active language. The
package includes Arabic. List `drf_standardized_responses` in `INSTALLED_APPS` so that Django
finds its translations; your own `locale` directory takes precedence and can add other
languages.

### `EMPTY_DATA`

Default: `{}`. What `data` holds when there is none. `None` gives `"data": null`.

### `DATA_IN_ERRORS`

Default: `True`. Set it to `False` to leave the empty `data` out of errors.

### `STRICT_ENVELOPE_DETECTION`

Default: `False`, which takes any dictionary with both `success` and `message` for a finished
body and sends it as it is. That is convenient if you build bodies by hand, and wrong if a
payload has those two names for its own reasons.

Set it to `True` to recognise only bodies made by `StandardResponse` and the pagination
classes. Everything else is wrapped.

## Errors

### `EXPOSE_HTTP404_MESSAGE`

Default: `True`, which sends the text of an `Http404` to the client. `get_object_or_404`
writes the model name there: "No Invoice matches the given query." Set it to `False` to send
"Not found." instead. DRF's own `NotFound("...")` is not affected, since you wrote that text
for the client.

### `UNHANDLED_EXCEPTIONS`

What happens to an exception that DRF does not know, such as a `KeyError` in your view.

| Value | Result |
| --- | --- |
| `"respond"` (default) | A generic 500 in the standard format |
| `"raise"` | Django handles it: its debug page, or your `handler500` |
| `"raise_in_debug"` | `"raise"` while `DEBUG` is on, otherwise `"respond"` |

In every case the traceback is logged, error trackers are told, and an `ATOMIC_REQUESTS`
transaction is rolled back.

### `ERROR_CODES`

Default: `False`. Set it to `True` to add codes that programs can rely on: `code` for the
response, and `error_codes` with the same structure as `errors`.

```json
{
  "success": false,
  "message": "Validation failed",
  "code": "validation_error",
  "data": {},
  "errors": {"email": ["Enter a valid email address."]},
  "error_codes": {"email": ["invalid"]}
}
```

See [Errors](errors.md) for where codes come from and how to set your own.

### `ERROR_FORMAT`

Default: `"envelope"`. Set it to `"problem"` to send errors as
[RFC 9457](https://www.rfc-editor.org/rfc/rfc9457) problem details. Successful responses keep
the envelope. See [Errors](errors.md#problem-details).

### `PROBLEM_TYPE_URI`

Default: `"about:blank"`. The `type` of a problem. `{code}` in it is replaced by the error's
code, so `"https://api.example.com/errors/{code}"` can point to a page about each error.

## Request ids

### `REQUEST_ID`

Default: `False`. Set it to `True` to add the id of the request to every body, under
`meta.request_id`, or as the `request_id` member of a problem. See
[Request ids](request-ids.md).

### `REQUEST_ID_HEADER`

Default: `"X-Request-ID"`. The header an id is read from and sent back in. This applies to the
whole project; a view cannot override it.
