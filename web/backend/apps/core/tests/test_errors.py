"""One error format everywhere, and the rate limits that produce one of those errors."""

import logging
from typing import Any

import pytest
from django.test import Client
from rest_framework.throttling import SimpleRateThrottle

from apps.core.throttling import ScopedThrottle
from apps.stats.services import figures

pytestmark = pytest.mark.django_db


def assert_error_shape(body: dict[str, Any], code: str) -> dict[str, Any]:
    assert set(body) == {"error"}
    assert set(body["error"]) == {"code", "message", "details"}
    assert body["error"]["code"] == code
    assert isinstance(body["error"]["message"], str)
    error: dict[str, Any] = body["error"]
    return error


# --- the format ---------------------------------------------------------------------------


def test_an_unknown_url_under_the_api_is_json_not_an_html_page() -> None:
    response = Client().get("/api/v1/no-such-thing")

    assert response.status_code == 404
    assert response["Content-Type"].startswith("application/json")
    assert_error_shape(response.json(), "not_found")


def test_a_validation_error_names_each_bad_field() -> None:
    response = Client().get("/api/v1/loads", {"cargo_type": "gold", "limit": "0"})

    error = assert_error_shape(response.json(), "validation_error")
    assert response.status_code == 400
    assert set(error["details"]) == {"cargo_type", "limit"}


def test_a_wrong_method_is_a_405_in_the_same_format() -> None:
    response = Client().post("/api/v1/loads", {})

    assert response.status_code == 405
    assert_error_shape(response.json(), "method_not_allowed")


def test_a_format_the_api_cannot_produce_is_a_406_in_the_same_format() -> None:
    response = Client().get("/api/v1/loads", headers={"Accept": "application/xml"})

    assert response.status_code == 406
    assert_error_shape(response.json(), "not_acceptable")


def test_a_server_fault_is_a_500_that_does_not_leak_what_went_wrong(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    def explode() -> None:
        raise RuntimeError("password=hunter2 in /srv/app/secret.py")

    monkeypatch.setattr(figures, "overview", explode)
    caplog.set_level(logging.ERROR)

    response = Client(raise_request_exception=False).get("/api/v1/stats/overview")

    assert response.status_code == 500
    assert "hunter2" not in response.content.decode()
    assert "secret.py" not in response.content.decode()
    assert_error_shape(response.json(), "internal_error")
    # the fault is logged for us (client mistakes, a 400 or 404, are not: see log_filters)
    assert "Internal Server Error: /api/v1/stats/overview" in caplog.text


# --- rate limits --------------------------------------------------------------------------


@pytest.fixture
def three_a_minute(monkeypatch: pytest.MonkeyPatch) -> None:
    rates = SimpleRateThrottle.THROTTLE_RATES
    monkeypatch.setitem(rates, "public", "3/min")
    monkeypatch.setitem(rates, "stream", "2/min")


@pytest.mark.usefixtures("three_a_minute")
def test_the_request_over_the_limit_is_a_429_that_says_when_to_come_back() -> None:
    client = Client()
    for _ in range(3):
        assert client.get("/api/v1/locations").status_code == 200

    response = client.get("/api/v1/locations")

    assert response.status_code == 429
    error = assert_error_shape(response.json(), "throttled")
    wait = error["details"]["retry_after_seconds"]
    assert isinstance(wait, int)
    assert 1 <= wait <= 60
    assert response["Retry-After"] == str(wait)


@pytest.mark.usefixtures("three_a_minute")
def test_every_public_endpoint_shares_the_limit_of_its_scope() -> None:
    client = Client()
    paths = ["/api/v1/locations", "/api/v1/loads", "/api/v1/loads/map"]
    assert [client.get(path).status_code for path in paths] == [200, 200, 200]

    assert client.get("/api/v1/stats/overview").status_code == 429


@pytest.mark.usefixtures("three_a_minute")
def test_each_client_address_has_its_own_count() -> None:
    first = Client(REMOTE_ADDR="203.0.113.1")
    second = Client(REMOTE_ADDR="203.0.113.2")
    for _ in range(3):
        first.get("/api/v1/locations")

    assert first.get("/api/v1/locations").status_code == 429
    assert second.get("/api/v1/locations").status_code == 200


@pytest.mark.usefixtures("three_a_minute")
def test_a_forged_forwarded_for_header_does_not_buy_a_fresh_limit() -> None:
    client = Client(REMOTE_ADDR="203.0.113.1")
    for i in range(3):
        client.get("/api/v1/locations", headers={"X-Forwarded-For": f"198.51.100.{i}"})

    response = client.get("/api/v1/locations", headers={"X-Forwarded-For": "198.51.100.99"})

    assert response.status_code == 429


@pytest.mark.usefixtures("three_a_minute")
def test_health_and_the_stream_have_limits_of_their_own() -> None:
    client = Client()
    for _ in range(3):
        client.get("/api/v1/locations")
    assert client.get("/api/v1/locations").status_code == 429

    # exhausting the public limit does not stop the health probe
    assert client.get("/api/v1/health").status_code in {200, 503}

    # the stream counts separately: 2 a minute here, and a refused one costs nothing
    for _ in range(2):
        assert client.get("/api/v1/loads/stream", {"last_event_id": "bad"}).status_code == 400
    assert client.get("/api/v1/loads/stream", {"last_event_id": "bad"}).status_code == 429


def test_when_the_counter_store_is_down_requests_are_let_through(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    class Broken:
        def get(self, *args: Any, **kwargs: Any) -> Any:
            raise ConnectionError("redis is down")

        set = get

    monkeypatch.setattr(ScopedThrottle, "cache", Broken())
    caplog.set_level(logging.WARNING)

    response = Client().get("/api/v1/locations")

    assert response.status_code == 200  # a broken limiter must not take the site down
    assert "Rate limiter unavailable" in caplog.text
