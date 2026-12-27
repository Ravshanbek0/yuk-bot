"""Settings shared by every environment. What differs lives in dev, prod and test."""

import re
from pathlib import Path
from urllib.parse import urlparse

import environ
from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent.parent
env = environ.Env()

# Who keeps the demo alive. "celery": a worker and a beat process (development, a VPS).
# "inprocess": the web process itself, and only while someone is watching, so the whole site is
# one free web service (see docs/DEPLOY.md and the Phase 7 notes in docs/DECISIONS.md).
SUPPORTED_DEMO_CLOCKS = ("celery", "inprocess")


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


def validate_webhook_secret(value: str) -> str:
    """Empty switches the Telegram bot off. Telegram allows A-Z a-z 0-9 _ - only."""
    if value and not re.fullmatch(r"[A-Za-z0-9_-]{16,256}", value):
        raise ImproperlyConfigured(
            "TELEGRAM_WEBHOOK_SECRET must be 16 to 256 letters, digits, '_' or '-'."
        )
    return value


def validate_webapp_url(value: str) -> str:
    """Telegram opens a Web App only from an https address. Empty means no button."""
    if value and not (value.startswith("https://") and urlparse(value).hostname):
        raise ImproperlyConfigured("TELEGRAM_WEBAPP_URL must be an https:// address.")
    return value


def validate_stale_limit(stale_after: int, drip_max: int) -> int:
    """A pause the clock itself makes between two loads must never look like an idle site."""
    if stale_after < 2 * drip_max:
        raise ImproperlyConfigured(
            f"DEMO_STALE_AFTER_SECONDS={stale_after} must be at least twice "
            f"DEMO_DRIP_MAX_SECONDS ({drip_max}), or a normal gap between two loads "
            "would be taken for a site that was left idle."
        )
    return stale_after


def validate_demo_clock(value: str) -> str:
    if value not in SUPPORTED_DEMO_CLOCKS:
        supported = ", ".join(SUPPORTED_DEMO_CLOCKS)
        raise ImproperlyConfigured(
            f"DEMO_CLOCK={value!r} is not supported. Use one of: {supported}."
        )
    return value


SECRET_KEY = env("DJANGO_SECRET_KEY")
DEBUG = False
ALLOWED_HOSTS: list[str] = env.list("DJANGO_ALLOWED_HOSTS", default=["localhost", "127.0.0.1"])
# Render names the service's public host in this variable.
if render_host := env("RENDER_EXTERNAL_HOSTNAME", default=""):
    ALLOWED_HOSTS.append(render_host)

DATA_SOURCE = validate_data_source(env("DATA_SOURCE", default="demo"))
DEMO_CLOCK = validate_demo_clock(env("DEMO_CLOCK", default="celery"))

# Origins (scheme and host, no path) whose pages may call this API from a browser.
CORS_ALLOWED_ORIGINS: list[str] = env.list("CORS_ALLOWED_ORIGINS", default=[])

INSTALLED_APPS = [
    "rest_framework",
    "drf_spectacular",
    "apps.core",
    "apps.geo",
    "apps.loads",
    "apps.ingest",
    "apps.stats",
    "apps.tgbot",
]

# No sessions, no auth, no admin: the public site has no accounts, so none of that
# attack surface exists.
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    # Answers the browser's cross-origin questions when the site and the API are on different
    # hosts (Vercel and Render). Does nothing while CORS_ALLOWED_ORIGINS is empty.
    "apps.core.cors.CorsMiddleware",
    "django.middleware.common.CommonMiddleware",
    # Resumes the demo's clock after the site has been idle (only with DEMO_CLOCK=inprocess).
    "apps.ingest.middleware.DemoCatchUpMiddleware",
]

ROOT_URLCONF = "config.urls"
ASGI_APPLICATION = "config.asgi.application"

# URLs have no trailing slash, as in the API contract.
APPEND_SLASH = False

DATABASES = {"default": env.db("DATABASE_URL")}
# Neon's pooled endpoint (PgBouncer in transaction mode) cannot keep a server-side cursor between
# statements. Set DATABASE_POOLED=true when DATABASE_URL points at a pooler.
DATABASES["default"]["DISABLE_SERVER_SIDE_CURSORS"] = env.bool("DATABASE_POOLED", default=False)
if DATABASES["default"]["DISABLE_SERVER_SIDE_CURSORS"]:
    # The same pooler may hand each statement to a different server connection, where a
    # statement prepared earlier does not exist. psycopg prepares after 5 uses by default.
    DATABASES["default"].setdefault("OPTIONS", {})["prepare_threshold"] = None
# 0 closes the connection after each request: right for a database that suspends when idle.
DATABASES["default"]["CONN_MAX_AGE"] = env.int("DATABASE_CONN_MAX_AGE", default=0)
DATABASES["default"]["CONN_HEALTH_CHECKS"] = True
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

# Shared cache: rate-limit counters and cached statistics. Short timeouts, so a Redis
# that stops answering slows the API a little instead of hanging it.
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": REDIS_URL,
        "KEY_PREFIX": "lfm",
        "OPTIONS": {"socket_connect_timeout": 1, "socket_timeout": 1},
    }
}

# Live stream. A Redis Stream is both the pub/sub channel and the replay log, which is
# what makes `Last-Event-ID` resume possible. About 2000 events cover several hours.
EVENT_STREAM_KEY = "lfm:events"
EVENT_STREAM_MAXLEN = 2000
STREAM_HEARTBEAT_SECONDS = 15
# Connections are recycled so a stuck one cannot live forever; clients resume seamlessly.
# On a host that puts idle services to sleep, a stream that is recycled more often than the idle
# limit doubles as the visitor's "I am still here" request (Render: 15 minutes, so use 600).
STREAM_MAX_SECONDS = env.int("STREAM_MAX_SECONDS", default=900)
STREAM_RETRY_MS = 3000
# Each open stream is one task and one Redis connection. Past this the server answers 503
# (with Retry-After) instead of running out of connections for everyone.
STREAM_MAX_CONNECTIONS = env.int("STREAM_MAX_CONNECTIONS", default=500)

# Demo liveness (brief 5.5): a new load every DEMO_DRIP_MIN..MAX seconds. Released loads
# live a few hours, so the number of active loads settles instead of growing; the limit is
# a backstop that stops the release if anything ever pushes the total past it.
DEMO_ACTIVE_LIMIT = env.int("DEMO_ACTIVE_LIMIT", default=2000)
DEMO_DRIP_MIN_SECONDS = env.int("DEMO_DRIP_MIN_SECONDS", default=10)
DEMO_DRIP_MAX_SECONDS = env.int("DEMO_DRIP_MAX_SECONDS", default=25)
DEMO_DRIP_LIFETIME_HOURS = (1, 6)
DEMO_HISTORY_DAYS = 90
# DEMO_CLOCK=inprocess: the clock stops this long after the last viewer leaves, and when the
# newest demo load is older than the stale limit the site was idle: its active loads are moved
# forward in time (apps/ingest/clock.py).
DEMO_CLOCK_GRACE_SECONDS = env.int("DEMO_CLOCK_GRACE_SECONDS", default=60)
DEMO_STALE_AFTER_SECONDS = env.int("DEMO_STALE_AFTER_SECONDS", default=120)
validate_stale_limit(DEMO_STALE_AFTER_SECONDS, DEMO_DRIP_MAX_SECONDS)

# The Telegram bot (apps/tgbot). Both empty by default: no secret, no bot; no URL, no Web App
# button. The bot's own token is never a setting of the server: replies go out as the answer
# to Telegram's request, so the server never calls Telegram (see apps/tgbot/views.py).
TELEGRAM_WEBHOOK_SECRET = validate_webhook_secret(env("TELEGRAM_WEBHOOK_SECRET", default=""))
TELEGRAM_WEBAPP_URL = validate_webapp_url(env("TELEGRAM_WEBAPP_URL", default=""))

# `expires` drops a tick that nobody picked up in time. Without it, a worker that is down for
# an hour would come back to thousands of stale one-second ticks.
CELERY_BEAT_SCHEDULE: dict[str, dict[str, object]] = {
    "expire-due-loads": {
        "task": "ingest.expire_due",
        "schedule": 10.0,
        "options": {"expires": 30},
    },
}
if DATA_SOURCE == "demo":
    CELERY_BEAT_SCHEDULE |= {
        # Ticks every second; the task itself decides when the next load is due.
        "demo-drip": {"task": "ingest.demo_drip", "schedule": 1.0, "options": {"expires": 5}},
        "demo-prune": {
            "task": "ingest.demo_prune",
            "schedule": 3600.0,
            "options": {"expires": 600},
        },
    }

REST_FRAMEWORK = {
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_PARSER_CLASSES": ["rest_framework.parsers.JSONParser"],
    "DEFAULT_AUTHENTICATION_CLASSES": [],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.AllowAny"],
    "UNAUTHENTICATED_USER": None,
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "EXCEPTION_HANDLER": "apps.core.errors.exception_handler",
    "DEFAULT_THROTTLE_CLASSES": ["apps.core.throttling.PublicThrottle"],
    "DEFAULT_THROTTLE_RATES": {
        "public": env("THROTTLE_PUBLIC", default="240/min"),
        "stream": env("THROTTLE_STREAM", default="20/min"),
        "health": env("THROTTLE_HEALTH", default="300/min"),
        "telegram": env("THROTTLE_TELEGRAM", default="600/min"),
    },
    # How many reverse proxies stand in front of the app. 0 means the X-Forwarded-For
    # header is ignored, so a client cannot dodge its limit by forging it. The production
    # Compose file sets 1 when the proxy is added (Phase 7).
    "NUM_PROXIES": env.int("NUM_PROXIES", default=0),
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
        "CargoTypeEnum": "apps.loads.vocab.CargoType",
        "TruckTypeEnum": "apps.loads.vocab.TruckType",
        "CurrencyEnum": "apps.loads.models.Currency",
        "LoadStatusEnum": "apps.loads.models.LoadStatus",
        "LocationKindEnum": "apps.geo.models.LocationKind",
    },
}

LOG_LEVEL = env("LOG_LEVEL", default="INFO")

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "plain": {"format": "%(asctime)s %(levelname)s %(name)s: %(message)s"},
    },
    "filters": {"no_query_string": {"()": "apps.core.log_filters.NoQueryString"}},
    "handlers": {
        "console": {"class": "logging.StreamHandler", "formatter": "plain"},
    },
    "loggers": {
        # What a visitor types must not end up in the logs (it can be anything, a phone
        # number included). Two places would write it. Django logs the path of every 4xx
        # request: a 400 or 404 is the visitor's mistake, not a fault of ours, so only
        # server errors are logged. And uvicorn's access line ends with the query string,
        # which is where a search box text lands: the filter cuts it off.
        "django.request": {"level": "ERROR"},
        "uvicorn.access": {"filters": ["no_query_string"]},
    },
    "root": {"handlers": ["console"], "level": LOG_LEVEL},
}
