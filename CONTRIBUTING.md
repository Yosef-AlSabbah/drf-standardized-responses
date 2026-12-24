# Contributing

Thank you for helping. This page explains how to make a change that can be merged
quickly.

## Before you start

- For a bug fix or a documentation change, open a pull request.
- For a new feature or a change to any response, open an issue first. Many projects
  depend on the exact JSON this package produces, so the design matters more than the
  code.
- Take part under the [code of conduct](CODE_OF_CONDUCT.md).

## You want to ...

| You want to | Do this |
| --- | --- |
| Ask a question | [Open a question](https://github.com/Yosef-AlSabbah/drf-standardized-responses/issues/new?template=question.yml) |
| Report a bug | [Open a bug report](https://github.com/Yosef-AlSabbah/drf-standardized-responses/issues/new?template=bug_report.yml) with a small example |
| Suggest a feature | [Open a feature request](https://github.com/Yosef-AlSabbah/drf-standardized-responses/issues/new?template=feature_request.yml) |
| Report a vulnerability | Follow the [security policy](SECURITY.md), never an issue |
| Fix something | Follow the steps below |

## Set up

You need [uv](https://docs.astral.sh/uv/getting-started/installation/). It installs
Python and everything else.

Fork the repository, clone your fork, and in it run:

```bash
uv sync
```

```bash
uv run pre-commit install
```

The second command is optional and needs Python 3.11 or later. It checks the files you change at each
commit.

Create your branch from `master`.

## Check your change before pushing

Run the tests with one set of versions:

```bash
uv run pytest
```

Check style, formatting, types and documentation:

```bash
uv run tox run -e lint,typing,docs
```

Run everything on every supported version, as CI does. `uv` downloads the Python
versions you do not have:

```bash
uv run tox run-parallel
```

## Tests

- A bug fix needs a test that fails without it.
- `tests/compat` pins the exact JSON produced with no settings. If your change makes one
  of those tests fail, existing users will see the change too. Make it opt-in, or explain
  in the pull request why the old output was a bug.
- A warning fails the test run, which is how we find out about deprecations early.

## Documentation

The pages are in `docs/`. To see them as a site:

```bash
uv run mkdocs serve
```

If you add a setting, describe it in `docs/settings.md` and list it in `README.md`. If you change
the format, change `docs/specification.md` and `docs/response.schema.json`. Tests check all of
these. After you edit a translation, run
`uv run --with polib python scripts/compile_messages.py`.

## Rules of the code

- **Existing users come first.** With no settings, an upgrade does not change a response.
- **Django and Django REST Framework are the only required dependencies.** Support for
  anything else is optional and is imported only when used.
- **Never hide an error.** A swallowed exception must still reach the log, the error
  tracker and the transaction.
- **Never send internal details to a client**, such as an exception's text.
- Every public module, class, function and setting has a docstring that covers its
  parameters, return value and exceptions. Add an example where it helps.
- Comments explain why, not what.
- Add a line to `CHANGELOG.md` under "Unreleased" if users will notice the change.

The maintainer's steps for a release are in [docs/releasing.md](docs/releasing.md).

## Licensing

The project uses the [BSD 3-Clause licence](LICENSE). By contributing, you agree that your
contribution is released under it. There is no contributor licence agreement to sign, and
you keep the copyright to your work.
