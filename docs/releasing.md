# Releasing

For the maintainer.

## Once

1. On PyPI, open the project's **Publishing** page and add a GitHub publisher: owner
   `Yosef-AlSabbah`, repository `drf-standardized-responses`, workflow `publish.yml`, environment
   `pypi`.
2. On GitHub, under **Settings → Environments**, create the environment `pypi` and add yourself as a
   required reviewer. Each upload then waits for your approval.
3. After the first release this way, delete the secrets `PYPI_API_TOKEN` and `GH_PACKAGES_TOKEN`, and
   revoke the token on PyPI.

## Each time

1. In a pull request, set `__version__` in `src/drf_standardized_responses/__init__.py`. In
   `CHANGELOG.md`, rename "Unreleased" to the version and the date.
2. Merge it, and wait for CI on `master` to pass.
3. On GitHub, draft a new release from `master` with a new tag: `v` and the version, such as
   `v0.2.0`. Copy the changelog entry into it.
4. Publish the release. This starts `publish.yml`, which checks that the tag matches the version,
   tests the built packages, waits for your approval, and uploads them.
5. Check it: `pip install --upgrade drf-standardized-responses` in a new environment.

A version on PyPI cannot be replaced. If something is wrong with it, yank it there and release the
next patch version.
