"""Settings shared by every environment. What differs lives in dev, prod and test."""

from pathlib import Path

import environ
from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent.parent
env = environ.Env()

# Sources the ingest layer knows how to read. Only synthetic data exists in this
# version; a real source is added here later without touching the API or the UI.
SUPPORTED_DATA_SOURCES = ("demo",)


def validate_data_source(value: str) -> str:
    """Fail at startup, not at the first request, when the source is not supported."""
    if value not in SUPPORTED_DATA_SOURCES:
        supported = ", ".join(SUPPORTED_DATA_SOURCES)
        raise ImproperlyConfigured(
            f"DATA_SOURCE={value!r} is not supported. Use one of: {supported}."
        )
    return value


SECRET_KEY = env("DJANGO_SECRET_KEY")
DEBUG = False
ALLOWED_HOSTS: list[str] = env.list("DJANGO_ALLOWED_HOSTS", default=["localhost", "127.0.0.1"])

DATA_SOURCE = validate_data_source(env("DATA_SOURCE", default="demo"))

INSTALLED_APPS = [
    "rest_framework",
    "drf_spectacular",
    "apps.core",
    "apps.geo",
    "apps.loads",
    "apps.ingest",
]

# No sessions, no auth, no admin: the public site has no accounts, so none of that
# attack surface exists.
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.common.CommonMiddleware",
]

ROOT_URLCONF = "config.urls"
ASGI_APPLICATION = "config.asgi.application"

# URLs have no trailing slash, as in the API contract.
APPEND_SLASH = False

DATABASES = {"default": env.db("DATABASE_URL")}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Times are stored in UTC and converted to Asia/Tashkent only for display.
LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Tashkent"
USE_TZ = True

REDIS_URL = env("REDIS_URL")

CELERY_BROKER_URL = REDIS_URL
# Results are kept for five minutes only. Real tasks are fire-and-forget; this lets
# `make smoke` read the answer of core.ping and so prove the worker ran the task.
CELERY_RESULT_BACKEND = REDIS_URL
CELERY_RESULT_EXPIRES = 300
CELERY_TIMEZONE = "UTC"
CELERY_TASK_TIME_LIMIT = 60
CELERY_BROKER_CONNECTION_RETRY_ON_STARTUP = True

REST_FRAMEWORK = {
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_PARSER_CLASSES": ["rest_framework.parsers.JSONParser"],
    "DEFAULT_AUTHENTICATION_CLASSES": [],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.AllowAny"],
    "UNAUTHENTICATED_USER": None,
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
}

SPECTACULAR_SETTINGS = {
    "TITLE": "Live Freight Map API",
    "DESCRIPTION": "Public, read-only API for freight loads across Uzbekistan. Demo data only.",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "SCHEMA_PATH_PREFIX": r"/api/v1",
    "ENUM_NAME_OVERRIDES": {
        "ComponentStateEnum": "apps.core.serializers.COMPONENT_STATES",
        "HealthStatusEnum": "apps.core.serializers.HEALTH_STATUSES",
    },
}

LOG_LEVEL = env("LOG_LEVEL", default="INFO")

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "plain": {"format": "%(asctime)s %(levelname)s %(name)s: %(message)s"},
    },
    "handlers": {
        "console": {"class": "logging.StreamHandler", "formatter": "plain"},
    },
    "root": {"handlers": ["console"], "level": LOG_LEVEL},
}
