# Pagination

The items are in `data`, and the position is in `meta.pagination`.

| Class | Use it for | Members of `meta.pagination` |
| --- | --- | --- |
| `StandardPagination` | Numbered pages: `?page=2&page_size=20` | `next`, `previous`, `count`, `current_page`, `total_pages`, `page_size` |
| `StandardLimitOffsetPagination` | Any slice: `?limit=20&offset=40` | `next`, `previous`, `count`, `limit`, `offset` |
| `StandardCursorPagination` | Large or fast-growing lists | `next`, `previous`, `page_size` |

All are in `drf_standardized_responses.pagination`. Set one for the project:

```python
REST_FRAMEWORK = {
    "DEFAULT_PAGINATION_CLASS": "drf_standardized_responses.pagination.StandardPagination",
}
```

or for a view, with `pagination_class`.

## Page sizes

The default is 10 items, and a client may ask for up to 100. **DRF's `PAGE_SIZE` setting has no
effect on these classes.** To change the sizes, make a subclass:

```python
class LargePagination(StandardPagination):
    page_size = 50
    max_page_size = 500
```

`StandardLimitOffsetPagination` calls these `default_limit` and `max_limit`.

## Cursors

Cursor pagination does not count the rows, so it stays fast on large tables, and items do not
repeat or go missing when rows are added while someone is reading. In return, a client can only
follow the links. As in DRF, it orders by `-created` unless you say otherwise:

```python
class EventPagination(StandardCursorPagination):
    ordering = "-occurred_at"
```

## Your own pagination class

Combine it with `StandardPaginationMixin` and say what goes in `meta.pagination`:

```python
class CountlessPagination(StandardPaginationMixin, MyPagination):
    def get_pagination_meta(self):
        return {"next": self.get_next_link(), "previous": self.get_previous_link()}

    def get_pagination_schema(self):  # only for OpenAPI
        link = {"type": "string", "nullable": True, "example": None}
        return {"next": link, "previous": link}
```

A pagination class without the mixin works too, but its whole body, with DRF's `count`, `next`,
`previous` and `results`, ends up inside `data`.
