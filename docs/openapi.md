# OpenAPI

[drf-spectacular](https://drf-spectacular.readthedocs.io/) describes what your serializers
return. It cannot know that the renderer wraps it, so its schema would not match your
responses. This package includes a schema class that corrects this.

```bash
pip install "drf-standardized-responses[spectacular]"
```

```python
REST_FRAMEWORK = {
    "DEFAULT_SCHEMA_CLASS": "drf_standardized_responses.openapi.StandardAutoSchema",
}
```

Then set up drf-spectacular as usual.

## What it does

- Success responses are described inside the whole body, with `meta.pagination` for lists that
  use one of the [pagination classes](pagination.md).
- Examples from `OpenApiExample` are put in the body too, so write only the payload.
- Your [settings](settings.md) apply, including those of a view and of `SELECTOR`. The selector
  gets a request that has only a path and a method. A view that opted out is described by
  drf-spectacular alone.
- With `ERROR_FORMAT: "problem"`, errors are described as `application/problem+json`.
- Expected errors are added, unless you declare them yourself:

  | Status | Added to |
  | --- | --- |
  | 400 | `POST`, `PUT` and `PATCH` |
  | 401 | views with a permission other than `AllowAny`, if their first authentication class can answer 401 |
  | 403 | views with a permission other than `AllowAny` |
  | 404 | URLs with a parameter |

## Declaring an error

A serializer given for an error status describes the `errors` field:

```python
@extend_schema(responses={200: OrderSerializer, 409: StockErrorSerializer})
def post(self, request): ...
```

## Changing which errors are added

```python
class ApiSchema(StandardAutoSchema):
    def get_error_statuses(self):
        return [*super().get_error_statuses(), "429"]
```

Add a text for the new status to `drf_standardized_responses.openapi.ERROR_DESCRIPTIONS`, or
leave its description empty.
