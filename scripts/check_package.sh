#!/usr/bin/env bash
# Install the wheel and the sdist, each into its own empty environment, and use
# the installed package. This finds files missing from the package, which the
# test suite cannot because it runs next to the source. The example project's tests
# then run against the installed package.
#
# Usage: scripts/check_package.sh <dist directory>
set -euo pipefail

example=$(realpath "$(dirname "$0")/../example")
dist=$(realpath "${1:?usage: $0 <dist directory>}")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"  # so that Python cannot import from the checkout

for package in "$dist"/*.whl "$dist"/*.tar.gz; do
    echo "== $(basename "$package")"
    uv venv --quiet --clear env
    uv pip install --quiet --python env/bin/python "$package"
    env/bin/python - <<'PYTHON'
from importlib import metadata, resources

from django.conf import settings

settings.configure()

import drf_standardized_responses
from drf_standardized_responses import exceptions, pagination, renderers

name = "drf-standardized-responses"
assert metadata.version(name) == drf_standardized_responses.__version__
assert "site-packages" in drf_standardized_responses.__file__
assert resources.files("drf_standardized_responses").joinpath("py.typed").is_file()

body = renderers.StandardResponseRenderer().render({"id": 1})
assert body == b'{"success":true,"message":"Operation successful","data":{"id":1}}', body
print("ok", metadata.version(name))
PYTHON
    # The example needs the optional integration, which the check above did without.
    uv pip install --quiet --python env/bin/python "$package[spectacular]"
    rm -rf example
    cp -r "$example" example
    env/bin/python example/manage.py test shop --verbosity 0
done
