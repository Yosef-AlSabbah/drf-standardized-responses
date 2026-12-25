# Changelog

All notable changes to this project are listed here. Version numbers follow
[semantic versioning](https://semver.org/); see `docs/compatibility.md` for what that covers.

## [0.2.0] - 2026-12-25

Upgrading needs no change to settings or code. The entries under "Fixed" are the
only changes to existing responses; `docs/upgrading.md` shows each before and after.

### Removed
- Support for Python 3.8 and 3.9, Django 3.2 to 4.1, and DRF 3.13 and 3.14. All
  have reached end of life. On an older Python, `pip` keeps installing 0.1.4. With
  an older Django or DRF, pin `drf-standardized-responses<0.2`, or `pip` may
  upgrade Django for you.

### Fixed
- An unexpected exception under `ATOMIC_REQUESTS` now rolls the transaction
  back. Until now the 500 response was sent and the partial writes were
  committed.
- An unexpected exception now sends Django's `got_request_exception` signal, so
  error trackers see it. **This affects tests:** Django's test client raises
  such exceptions, as it does for any other view. Use
  `APIClient(raise_request_exception=False)` in a test that checks the 500 body.
- Error responses keep the headers DRF sets, such as `WWW-Authenticate` on a 401
  and `Retry-After` on a 429.
- Responses with status 1xx, 204, 205 and 304 no longer have a body.
- An error response whose data is a list puts the list in `errors`, with the
  default message. Until now `message` held the Python representation of the
  list and `errors` was missing.
- `Http404` without a message gives "Not found." instead of an empty message.
  One raised with an object that is not text, as Django's URL resolver does,
  gives the same instead of listing URL patterns.
- A request that Django refuses inside a view, such as one over
  `DATA_UPLOAD_MAX_MEMORY_SIZE`, gets a 400 and an entry in the `django.security`
  log, as in any Django view. Until now it was a 500, so any client could raise
  false alarms about crashes, and the security log had no trace of it.
- The renderer no longer removes `message` from the dict a view returned.
- `StandardPagination` describes its own response in OpenAPI schemas. It used to
  describe DRF's.
- The browsable API shows filter controls on lists that use `StandardPagination`.

### Added
- Tested support for Django 5.2, 6.0 and 6.1, DRF 3.15 to 3.18, and Python 3.13
  to 3.15.
- The `DRF_STANDARDIZED_RESPONSES` setting: field names, default messages, empty
  data, strict recognition of finished bodies, hiding `Http404` text, and what to
  do with unexpected exceptions. See `docs/settings.md`. Nothing changes unless
  you set something.
- Views can leave the standard format or override settings for themselves with a
  `standard_responses` attribute, a decorator for function-based views, or a
  `SELECTOR` function for whole apps and API versions.
- Stable error codes, with the `ERROR_CODES` setting or the `code` argument of
  `StandardResponse.error`.
- Errors as RFC 9457 problem details, with the `ERROR_FORMAT` setting.
- `drf_standardized_responses.views`: error views in the standard format for
  requests that never reach a DRF view, such as an unknown URL.
- Request ids: in bodies with the `REQUEST_ID` setting, in the `X-Request-ID`
  header with `RequestIDMiddleware`, and in logs with `RequestIDFilter`.
- `StandardLimitOffsetPagination` and `StandardCursorPagination`, and
  `StandardPaginationMixin` for your own pagination classes.
- OpenAPI schemas that match the real responses, with drf-spectacular and
  `drf_standardized_responses.openapi.StandardAutoSchema`.
- `drf_standardized_responses.testing`: assertions for the tests of an API.
- Tested support for asynchronous views with `adrf`.
- A benchmark, in `benchmarks/overhead.py`.
- Translatable default messages, with Arabic included.
- A system check that finds mistakes in the settings, if the package is in
  `INSTALLED_APPS`.
- Type hints for users of the package (`py.typed`), checked in strict mode.
- Documentation in `docs/`, a specification of the format that does not depend on
  Django, with a JSON Schema, and an example project.

### Changed
- The documentation no longer says that DRF's `PAGE_SIZE` changes the page size of
  `StandardPagination`. It never did; use a subclass.
- Releases go to PyPI by trusted publishing, from one workflow. The upload to
  GitHub Packages is gone: GitHub has no registry for Python packages.
- The licence is declared as the SPDX expression `BSD-3-Clause`.

## [0.1.4] - 2025-06-24
### Changed
- Updated author information with correct email contact
- Improved GitHub Actions workflow for automated publishing to PyPI and GitHub Packages

## [0.1.3] - 2025-06-24
### Added
- Comprehensive test suite with unit and integration tests
- Type annotations for improved IDE support
- Better error handling for Http404 exceptions
- Improved documentation with usage examples

### Fixed
- Fixed import issues (removed dependency on external drf_responsekit package)
- Fixed StandardResponseRenderer duplication issue
- Fixed variable initialization in exception handler
- Added proper error handling for various exception types

## [0.1.2] - Previous release
- Initial improvements for modern packaging and documentation.

## [0.1.1] - Initial release
- Basic functionality for standardized responses
- Standard response renderer
- Pagination support
- Exception handling
