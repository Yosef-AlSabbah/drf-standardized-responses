# Roadmap

Ideas, without dates. To help with one, or to suggest another,
[open an issue](https://github.com/Yosef-AlSabbah/drf-standardized-responses/issues).

## Before 1.0

- Decide which of the [recommended settings](settings.md#recommended-for-a-new-project) become
  defaults, and announce it a minor version ahead.
- Drop Django 4.2 and Python 3.10.

## Possible

- Other renderers, such as MessagePack or a faster JSON encoder. Today only JSON is wrapped.
- Rate limit headers and `meta` from DRF's throttles.
- More translations of the default messages.
- Typed clients: a TypeScript type for the format, generated from the
  [specification](specification.md).

## Not planned

- Support for the JSON:API format. Use
  [django-rest-framework-json-api](https://django-rest-framework-json-api.readthedocs.io/).
- Required dependencies other than Django and DRF.
