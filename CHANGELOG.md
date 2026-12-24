# Changelog

All notable changes to this project will be documented in this file.

## [Unreleased]

### Removed
- Support for Python 3.8 and 3.9, Django 3.2 to 4.1, and DRF 3.13 and 3.14. All
  have reached end of life. `pip` keeps installing 0.1.4 on those versions.

### Added
- Tested support for Django 5.2, 6.0 and 6.1, DRF 3.15 to 3.18, and Python 3.13
  to 3.15.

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
