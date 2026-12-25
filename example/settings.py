"""Settings of the example project. They are for a demonstration, not production."""

from pathlib import Path

SECRET_KEY = "only-for-the-example"  # noqa: S105
DEBUG = True
ALLOWED_HOSTS = ["localhost", "127.0.0.1"]
ROOT_URLCONF = "urls"
STATIC_URL = "/static/"
USE_TZ = True
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.staticfiles",
    "rest_framework",
    "drf_spectacular",
    "drf_standardized_responses",
    "shop",
]
MIDDLEWARE = [
    "drf_standardized_responses.request_id.RequestIDMiddleware",
    "django.middleware.common.CommonMiddleware",
]
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": Path(__file__).parent / "db.sqlite3",
    }
}
TEMPLATES = [
    {"BACKEND": "django.template.backends.django.DjangoTemplates", "APP_DIRS": True}
]

REST_FRAMEWORK = {
    "DEFAULT_RENDERER_CLASSES": [
        "drf_standardized_responses.renderers.StandardResponseRenderer",
        "rest_framework.renderers.BrowsableAPIRenderer",
    ],
    "EXCEPTION_HANDLER": (
        "drf_standardized_responses.exceptions.standardized_exception_handler"
    ),
    "DEFAULT_PAGINATION_CLASS": (
        "drf_standardized_responses.pagination.StandardPagination"
    ),
    "DEFAULT_SCHEMA_CLASS": "drf_standardized_responses.openapi.StandardAutoSchema",
}

DRF_STANDARDIZED_RESPONSES = {
    "ERROR_CODES": True,
    "REQUEST_ID": True,
    "STRICT_ENVELOPE_DETECTION": True,
    "EXPOSE_HTTP404_MESSAGE": False,
}
