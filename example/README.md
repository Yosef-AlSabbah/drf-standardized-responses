# Example project

A small shop that uses most of the package. From the root of the repository:

```bash
uv run python example/manage.py migrate
```

```bash
uv run python example/manage.py runserver
```

Then open <http://localhost:8000/api/products/> in a browser, or use `curl`:

| Try | To see |
| --- | --- |
| `curl localhost:8000/api/products/?page_size=2` | a page of a list |
| `curl -X POST localhost:8000/api/products/` | a validation error with codes |
| `curl -X POST localhost:8000/api/products/2/buy/` | a success with its own message |
| `curl -X POST localhost:8000/api/products/1/buy/` | an error with its own code |
| `curl localhost:8000/api/crash/` | an unexpected exception; look at the log too |
| `curl localhost:8000/health/` | a view that opted out |
| <http://localhost:8000/docs/> | the OpenAPI documentation |

`settings.py` has the configuration, and `shop/views.py` shows how little a view needs to know
about it.

Outside this repository, install what it needs with
`pip install "drf-standardized-responses[spectacular]"`.
