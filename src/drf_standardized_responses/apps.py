"""Django application configuration."""

from django.apps import AppConfig


class DrfStandardizedResponsesConfig(AppConfig):
    """
    Application configuration.

    Listing ``drf_standardized_responses`` in ``INSTALLED_APPS`` is optional: the
    package has no models and works from the ``REST_FRAMEWORK`` setting alone.
    """

    default_auto_field = "django.db.models.BigAutoField"
    name = "drf_standardized_responses"
    verbose_name = "DRF Standardized Responses"
