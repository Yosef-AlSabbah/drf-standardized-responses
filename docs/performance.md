# Performance

The package looks up its settings and puts your data inside a new dictionary. It never copies or
walks through the data of a successful response.

`benchmarks/overhead.py` compares it with DRF's own `JSONRenderer`:

| Settings | 1 object | 100 objects | 10,000 objects |
| --- | --- | --- | --- |
| Defaults | +2 µs | +2 to 4 µs (3 to 5%) | +60 to 110 µs (1 to 2%) |
| Codes, request id and a renamed key | +3 µs | +5 µs (7%) | +160 to 180 µs (2 to 3%) |
| A view that overrides settings | +11 µs | +14 µs (18%) | +150 to 180 µs (2 to 3%) |

This is the time to render the data only, on Python 3.13 with Django 6.1. A whole request also
includes routing, authentication, the database and the serializer, which take far longer.

Measure it on your machine, in about ten seconds:

```bash
uv run python benchmarks/overhead.py
```

The last rows compare DRF with itself, to show how much is noise.
