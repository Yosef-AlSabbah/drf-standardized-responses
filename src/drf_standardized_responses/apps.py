"""Django application configuration."""

from typing import Any

from django.apps import AppConfig
from django.core.checks import CheckMessage, Error, register
from django.core.exceptions import ImproperlyConfigured

from drf_standardized_responses.conf import get_config


class DrfStandardizedResponsesConfig(AppConfig):
    """
    Application configuration.

    Listing ``drf_standardized_responses`` in ``INSTALLED_APPS`` is optional: the
    package has no models and works from the ``REST_FRAMEWORK`` setting alone. Listing
    it adds a system check of the settings and the translations of the messages.
    """

    default_auto_field = "django.db.models.BigAutoField"
    name = "drf_standardized_responses"
    verbose_name = "DRF Standardized Responses"

    def ready(self) -> None:
        """Register the system check."""
        register(check_settings)


def check_settings(**_kwargs: Any) -> list[CheckMessage]:
    """
    Report a mistake in ``DRF_STANDARDIZED_RESPONSES`` at start-up.

    Without this check the mistake would surface at the first request.

    Returns:
        A list with one error, or an empty list.
    """
    try:
        get_config()
    except ImproperlyConfigured as exc:
        return [Error(str(exc), id="drf_standardized_responses.E001")]
    return []
