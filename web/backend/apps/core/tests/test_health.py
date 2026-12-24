from types import SimpleNamespace

import pytest
from django.db import OperationalError
from django.test import Client, override_settings

from apps.core.services import health
from apps.core.services.health import CheckResult


def _stub_checks(
    monkeypatch: pytest.MonkeyPatch, *, database: CheckResult, redis: CheckResult
) -> None:
    monkeypatch.setattr(health, "check_database", lambda: database)
    monkeypatch.setattr(health, "check_redis", lambda: redis)


def test_health_is_ok_when_everything_answers(monkeypatch: pytest.MonkeyPatch) -> None:
    _stub_checks(monkeypatch, database="ok", redis="ok")

    response = Client().get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "database": "ok",
        "redis": "ok",
        "data_source": "demo",
    }


@pytest.mark.parametrize(
    ("database", "redis"),
    [("down", "ok"), ("ok", "down"), ("down", "down")],
)
def test_health_is_503_and_names_what_is_down(
    monkeypatch: pytest.MonkeyPatch, database: CheckResult, redis: CheckResult
) -> None:
    _stub_checks(monkeypatch, database=database, redis=redis)

    response = Client().get("/api/v1/health")

    assert response.status_code == 503
    body = response.json()
    assert body["status"] == "degraded"
    assert body["database"] == database
    assert body["redis"] == redis


@pytest.mark.django_db
def test_database_check_succeeds_against_the_real_database() -> None:
    assert health.check_database() == "ok"


def test_database_check_reports_down_when_the_query_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def refuse() -> None:
        raise OperationalError("connection refused")

    monkeypatch.setattr(health, "connection", SimpleNamespace(cursor=refuse))

    assert health.check_database() == "down"


@override_settings(REDIS_URL="redis://127.0.0.1:1/0")  # nothing listens on port 1
def test_redis_check_reports_down_when_nothing_is_listening() -> None:
    assert health.check_redis() == "down"
