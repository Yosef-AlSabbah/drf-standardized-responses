# Request ids

A user reports an error and sends you the response. With a request id in it, you can find the
log lines that belong to it.

```python
MIDDLEWARE = [
    "drf_standardized_responses.request_id.RequestIDMiddleware",
    # the rest
]

DRF_STANDARDIZED_RESPONSES = {"REQUEST_ID": True}
```

```json
{
  "success": false,
  "message": "Internal server error",
  "data": {},
  "meta": {"request_id": "0f8c2a5e6b7d4c1f9a3e5d7b8c6a4f20"}
}
```

The setting puts the id in bodies. The middleware puts it in the response header and makes it
available to the logs. Each works without the other.

A body that a view built by hand, as a plain dictionary, is sent as it is and gets no id.

## In the logs

```python
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "filters": {
        "request_id": {"()": "drf_standardized_responses.request_id.RequestIDFilter"}
    },
    "formatters": {
        "default": {"format": "%(asctime)s %(levelname)s [%(request_id)s] %(message)s"}
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "filters": ["request_id"],
            "formatter": "default",
        }
    },
    "root": {"handlers": ["console"], "level": "INFO"},
}
```

## Where the id comes from

1. `request.request_id`, if your own middleware has set it.
2. The `X-Request-ID` header of the request, so that a proxy or another service can pass its id
   on. It may hold up to 128 letters, digits or `. _ : / + = -`. Anything else is ignored,
   because the value ends up in your logs.
3. Otherwise, a new random id.

A client can choose the value of the header. Use the id to search logs, never to decide
anything. To ignore ids from outside, have your proxy remove or overwrite the header.

A cached response, for example from `cache_page`, keeps the id of the request that filled the cache
in its body. The header always has the id of the current request.
