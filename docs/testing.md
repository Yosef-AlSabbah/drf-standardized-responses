# Testing your API

`drf_standardized_responses.testing` has three assertions. They work with pytest and
`unittest`, and follow your [settings](settings.md), so renaming a field does not break your
tests.

```python
from drf_standardized_responses.testing import (
    assert_error,
    assert_paginated,
    assert_success,
)


def test_create(client):
    order = assert_success(client.post("/orders/", {"sku": "A1"}), status=201)
    assert order["sku"] == "A1"


def test_create_without_sku(client):
    assert_error(client.post("/orders/", {}), status=400, fields=["sku"])


def test_list(client):
    orders = assert_paginated(client.get("/orders/"), count=25, length=10)
```

| Function | Checks | Returns |
| --- | --- | --- |
| `assert_success(response, status=)` | a success | the payload |
| `assert_paginated(response, count=, length=)` | one page of a list | the items |
| `assert_error(response, status=, code=, fields=)` | an error; `fields` are exactly those with errors | the whole body |

Everything after the response is optional. When a check fails, the message shows the status and
the body.

## Unexpected exceptions

Django's test client raises an exception that a view did not handle, although a real client gets
a 500. To test the response, turn that off:

```python
client = APIClient(raise_request_exception=False)
assert_error(client.get("/broken/"), status=500)
```
