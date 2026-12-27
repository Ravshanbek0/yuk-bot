"""Cross-origin access: only the listed origins, never credentials."""

import pytest
from asgiref.sync import async_to_sync
from django.test import AsyncClient, Client, override_settings

pytestmark = pytest.mark.django_db

SITE = "https://freight-map.example.app"


@pytest.fixture
def api_path() -> str:
    return "/api/v1/health"  # no database needed; the middleware does not care which path


@override_settings(CORS_ALLOWED_ORIGINS=[SITE])
def test_a_listed_origin_may_read_the_answer(api_path: str) -> None:
    response = Client().get(api_path, headers={"Origin": SITE})

    assert response["Access-Control-Allow-Origin"] == SITE
    assert "Origin" in response["Vary"]
    assert "Access-Control-Allow-Credentials" not in response


@override_settings(CORS_ALLOWED_ORIGINS=[SITE])
def test_any_other_origin_gets_no_permission(api_path: str) -> None:
    for origin in [
        "https://evil.example",
        SITE + ".evil.example",
        "http://freight-map.example.app",
    ]:
        response = Client().get(api_path, headers={"Origin": origin})
        assert "Access-Control-Allow-Origin" not in response, origin


@override_settings(CORS_ALLOWED_ORIGINS=[SITE])
def test_a_request_without_an_origin_is_not_touched(api_path: str) -> None:
    assert "Access-Control-Allow-Origin" not in Client().get(api_path)


@override_settings(CORS_ALLOWED_ORIGINS=[])
def test_an_empty_list_switches_it_off(api_path: str) -> None:
    response = Client().get(api_path, headers={"Origin": SITE})

    assert "Access-Control-Allow-Origin" not in response


@override_settings(CORS_ALLOWED_ORIGINS=[SITE])
def test_a_preflight_is_answered_without_reaching_the_api(api_path: str) -> None:
    response = Client().options(
        api_path,
        headers={
            "Origin": SITE,
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "last-event-id",
        },
    )

    assert response.status_code == 204
    assert response["Access-Control-Allow-Origin"] == SITE
    assert response["Access-Control-Allow-Methods"] == "GET, HEAD, OPTIONS"
    assert "Last-Event-ID" in response["Access-Control-Allow-Headers"]
    assert int(response["Access-Control-Max-Age"]) > 0


@override_settings(CORS_ALLOWED_ORIGINS=[SITE])
def test_a_preflight_from_an_unlisted_origin_is_not_answered_as_one(api_path: str) -> None:
    response = Client().options(
        api_path, headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "GET"}
    )

    assert response.status_code != 204
    assert "Access-Control-Allow-Origin" not in response


@override_settings(CORS_ALLOWED_ORIGINS=[SITE])
def test_it_works_the_same_in_front_of_an_async_view(api_path: str) -> None:
    client = AsyncClient()

    response = async_to_sync(client.get)(api_path, headers={"Origin": SITE})

    assert response["Access-Control-Allow-Origin"] == SITE
