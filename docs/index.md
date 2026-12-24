# drf-standardized-responses

One consistent JSON format for every Django REST Framework response. Your views stay as they are.

```json
{
  "success": true,
  "message": "Operation successful",
  "data": {"id": 7, "name": "Olive oil"}
}
```

## Install

```bash
pip install drf-standardized-responses
```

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

That is all. Each of the three works without the others:

| Part | Does |
| --- | --- |
| Renderer | Puts whatever a view returns in the format |
| Exception handler | Does the same for exceptions |
| Pagination class | Puts the items in `data` and the position in `meta.pagination` |

Add `"drf_standardized_responses"` to `INSTALLED_APPS` if you want `manage.py check` to check the
settings, or the messages translated.

## In a view

Nothing changes:

```python
class ProductViewSet(ModelViewSet):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer
```

To choose the message or add `meta`, use the helper:

```python
from drf_standardized_responses.responses import StandardResponse


class OrderView(APIView):
    def post(self, request):
        order = create_order(request.data)
        return StandardResponse.success(
            OrderSerializer(order).data,
            message="Order placed",
            meta={"estimated_days": 3},
            status_code=201,
        )
```

```python
return StandardResponse.error(
    "This item is out of stock.", code="out_of_stock", status_code=409
)
```

## Where to go next

- A new API: use the [recommended settings](settings.md#recommended-for-a-new-project).
- An existing API: [adopt the format one view at a time](settings.md#choosing-where-the-format-applies).
- Already using 0.1: [upgrade](upgrading.md).
- Writing a client, or a server in another framework: read the [specification](specification.md).
- See it run: the
  [example project](https://github.com/Yosef-AlSabbah/drf-standardized-responses/tree/master/example).
