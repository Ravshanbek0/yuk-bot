import importlib
from typing import Any

import pytest
from django.core.exceptions import ImproperlyConfigured

from config.settings.base import validate_data_source


def test_demo_is_the_supported_data_source() -> None:
    assert validate_data_source("demo") == "demo"


@pytest.mark.parametrize("value", ["bot_db", "", "DEMO", "telegram"])
def test_any_other_data_source_fails_at_startup(value: str) -> None:
    with pytest.raises(ImproperlyConfigured, match="not supported"):
        validate_data_source(value)


def test_production_refuses_a_placeholder_or_short_secret_key() -> None:
    # The test environment's key is short on purpose, so importing prod must fail.
    with pytest.raises(ImproperlyConfigured, match="placeholder or too short"):
        importlib.import_module("config.settings.prod")


def test_the_demo_clock_is_celery_unless_asked_otherwise() -> None:
    from config.settings.base import DEMO_CLOCK, validate_demo_clock

    assert DEMO_CLOCK == "celery"
    assert validate_demo_clock("inprocess") == "inprocess"


@pytest.mark.parametrize("value", ["", "Celery", "cron", "inprocess "])
def test_any_other_demo_clock_fails_at_startup(value: str) -> None:
    from config.settings.base import validate_demo_clock

    with pytest.raises(ImproperlyConfigured, match="not supported"):
        validate_demo_clock(value)


# A shape copied from a hosted PostgreSQL's connection string; the password is made up.
POOLED_URL = (
    "postgresql://app_owner:not-a-real-password@ep-example-pooler.c-9.eu-central-1.aws.example.tech"
    "/appdb?sslmode=require&channel_binding=require"
)


def database_with(monkeypatch: pytest.MonkeyPatch, **env: str) -> dict[str, Any]:
    """The default database settings that the given environment would produce.

    The settings module is read again for that, then once more with the real environment, so
    the other tests find it as they expect (it is the same module object both times: copy first).
    """
    from config.settings import base

    for key, value in env.items():
        monkeypatch.setenv(key, value)
    try:
        return dict(importlib.reload(base).DATABASES["default"])
    finally:
        monkeypatch.undo()
        importlib.reload(base)


def test_a_hosted_database_url_keeps_its_ssl_options(monkeypatch: pytest.MonkeyPatch) -> None:
    default = database_with(monkeypatch, DATABASE_URL=POOLED_URL, DATABASE_POOLED="true")

    assert default["HOST"] == "ep-example-pooler.c-9.eu-central-1.aws.example.tech"
    assert default["NAME"] == "appdb"
    assert default["OPTIONS"] == {
        "sslmode": "require",
        "channel_binding": "require",
        "prepare_threshold": None,  # no prepared statements through a pooler
    }
    assert default["DISABLE_SERVER_SIDE_CURSORS"] is True  # a pooler in transaction mode
    assert default["CONN_HEALTH_CHECKS"] is True


def test_a_plain_database_keeps_server_side_cursors(monkeypatch: pytest.MonkeyPatch) -> None:
    default = database_with(monkeypatch)

    assert default["DISABLE_SERVER_SIDE_CURSORS"] is False
    assert "prepare_threshold" not in default.get("OPTIONS", {})
    assert default["CONN_MAX_AGE"] == 0


def test_the_idle_limit_must_be_longer_than_the_gap_between_two_released_loads() -> None:
    from config.settings.base import validate_stale_limit

    assert validate_stale_limit(120, 25) == 120
    assert validate_stale_limit(50, 25) == 50
    with pytest.raises(ImproperlyConfigured, match="at least twice"):
        validate_stale_limit(20, 25)  # the setting I first tried by hand: it fired on its own


def test_the_telegram_bot_is_off_unless_it_is_given_a_secret() -> None:
    from django.conf import settings

    assert settings.TELEGRAM_WEBHOOK_SECRET == ""
    assert settings.TELEGRAM_WEBAPP_URL == ""


@pytest.mark.parametrize("value", ["", "abcdefghijklmnop", "Aa0_-" * 10, "x" * 256])
def test_a_webhook_secret_telegram_accepts_is_accepted(value: str) -> None:
    from config.settings.base import validate_webhook_secret

    assert validate_webhook_secret(value) == value


@pytest.mark.parametrize(
    "value", ["short", "x" * 257, "has space in it 123456", "ünïcode-secret-123456", "a+b/c=d" * 4]
)
def test_a_webhook_secret_telegram_would_refuse_fails_at_startup(value: str) -> None:
    from config.settings.base import validate_webhook_secret

    with pytest.raises(ImproperlyConfigured, match="TELEGRAM_WEBHOOK_SECRET"):
        validate_webhook_secret(value)


def test_the_web_app_address_must_be_https_or_empty() -> None:
    from config.settings.base import validate_webapp_url

    assert validate_webapp_url("") == ""
    assert validate_webapp_url("https://freight.example.app") == "https://freight.example.app"
    for bad in ("http://freight.example.app", "freight.example.app", "https://", "ftp://x.app"):
        with pytest.raises(ImproperlyConfigured, match="TELEGRAM_WEBAPP_URL"):
            validate_webapp_url(bad)
