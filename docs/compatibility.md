# Compatibility and versions

## Supported versions

| Django | Python | DRF |
| --- | --- | --- |
| 4.2 | 3.10, 3.12 | 3.15, 3.17 |
| 5.2 | 3.10, 3.11, 3.13, 3.14 | 3.16, 3.18 |
| 6.0 | 3.12, 3.14 | 3.17, 3.18 |
| 6.1 | 3.12 to 3.15 | 3.18 |

These combinations are tested for every change. Others in between should work.

The rule: every version of Django and Python that its own project still supports. Django 4.2 and
Python 3.10 have passed their end of life and are kept because many projects still use them. They
will be dropped in the next minor version. Dropping a version is always a minor release with a note
in the changelog, never a patch release.

An old version of Django or DRF working here does not make it safe. DRF before 3.18.2 has published
security advisories, and Django 4.2 gets no more fixes. Use the newest version of both that you can.

Optional: drf-spectacular 0.28 or later for [OpenAPI](openapi.md).

## Public API

These names are public. Everything else, and every name that starts with an underscore, can change
at any time.

| Module | Names |
| --- | --- |
| `renderers` | `StandardResponseRenderer` |
| `exceptions` | `standardized_exception_handler` |
| `responses` | `StandardResponse`, `Envelope`, `ProblemDetails` |
| `pagination` | `StandardPagination`, `StandardLimitOffsetPagination`, `StandardCursorPagination`, `StandardPaginationMixin` |
| `conf` | `ResponseSettings`, `ResponseConfig`, `get_config`, `config_for` |
| `decorators` | `standard_responses` |
| `codes` | `STATUS_CODES`, `code_for_status`, `code_for_exception`, `codes_in` |
| `request_id` | `RequestIDMiddleware`, `RequestIDFilter`, `get_request_id` |
| `views` | `bad_request`, `permission_denied`, `page_not_found`, `server_error` |
| `openapi` | `StandardAutoSchema`, `ERROR_DESCRIPTIONS` |
| `testing` | `assert_success`, `assert_paginated`, `assert_error` |

All [settings](settings.md) and the `standard_responses` attribute are public too, and so is the JSON.

## What a version number means

The project follows [semantic versioning](https://semver.org/).

- **Patch** (0.2.1): bug fixes.
- **Minor** (0.3.0): new features, and dropped versions of Python, Django or DRF. Before 1.0, a minor
  version may also remove something that was deprecated.
- **Major** (1.0.0): changes that can break a project.

A new setting never changes a response until you set it. A bug fix changes a response only if the old
one was clearly wrong, and the changelog says so.

## Deprecation

Something public is removed only after at least one minor release in which it still works and gives a
`DeprecationWarning` that names the replacement. The changelog lists it under "Deprecated".
