"""The endpoint Telegram calls: who may use it, and that it answers in Telegram's format."""

import json
import logging
from typing import Any

import pytest
from django.test import Client, override_settings
from rest_framework.throttling import SimpleRateThrottle

from apps.loads.tests.factories import make_load

URL = "/api/v1/telegram/webhook"
SECRET = "a-long-random-secret_for-tests"
HEADER = "X-Telegram-Bot-Api-Secret-Token"

pytestmark = pytest.mark.django_db


def update(text: str = "/start", chat_id: int = 99001) -> dict[str, Any]:
    return {
        "update_id": 10,
        "message": {
            "message_id": 1,
            "from": {"id": 5, "first_name": "Private Name", "username": "private_handle"},
            "chat": {"id": chat_id, "type": "private"},
            "text": text,
        },
    }


def post(body: object, secret: str | None = SECRET, client: Client | None = None) -> Any:
    headers = {} if secret is None else {HEADER: secret}
    return (client or Client()).post(
        URL, data=json.dumps(body), content_type="application/json", headers=headers
    )


# --- who may call it ----------------------------------------------------------------------


def test_with_no_secret_configured_the_bot_is_off_and_the_address_does_not_exist() -> None:
    response = post(update())  # TELEGRAM_WEBHOOK_SECRET is empty in tests

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


@override_settings(TELEGRAM_WEBHOOK_SECRET=SECRET)
@pytest.mark.parametrize("given", [None, "", "wrong", SECRET.upper(), SECRET + " ", "ä" * 20])
def test_a_request_without_the_right_secret_is_refused_and_not_answered(given: str | None) -> None:
    response = post(update(), secret=given)

    assert response.status_code == 403
    assert "sendMessage" not in response.content.decode()
    assert response.json()["error"]["code"] == "forbidden"  # the same code as Django's own 403


@override_settings(TELEGRAM_WEBHOOK_SECRET=SECRET)
def test_with_the_right_secret_the_reply_is_the_response_body_in_telegrams_format() -> None:
    response = post(update("/start"))

    assert response.status_code == 200
    assert response["Content-Type"] == "application/json"
    body = response.json()
    assert body["method"] == "sendMessage"
    assert body["chat_id"] == 99001
    assert "Live Freight Map" in body["text"]


@override_settings(TELEGRAM_WEBHOOK_SECRET=SECRET)
@pytest.mark.usefixtures("locations")
def test_loads_come_out_of_the_same_tables_as_the_site() -> None:
    make_load("a")

    body = post(update("/loads")).json()

    assert "Toshkent → Samarqand" in body["text"]


@override_settings(TELEGRAM_WEBHOOK_SECRET=SECRET)
@pytest.mark.parametrize(
    "body",
    [
        {"update_id": 1},
        {"update_id": 1, "edited_message": {"text": "/start"}},
        {"update_id": 1, "callback_query": {"id": "x"}},
        {"update_id": 1, "message": {"chat": {"id": 1, "type": "group"}, "text": "/start"}},
    ],
)
def test_an_update_with_nothing_to_answer_is_acknowledged_with_an_empty_object(
    body: dict[str, Any],
) -> None:
    response = post(body)

    assert response.status_code == 200
    assert response.json() == {}


@override_settings(TELEGRAM_WEBHOOK_SECRET=SECRET)
def test_a_body_that_is_not_a_json_object_is_a_400_in_the_usual_error_format() -> None:
    for bad in (["not", "an", "object"], "text", 5):
        response = post(bad)
        assert response.status_code == 400
        assert response.json()["error"]["code"] == "validation_error"

    broken = Client().post(
        URL, data="{nope", content_type="application/json", headers={HEADER: SECRET}
    )
    assert broken.status_code == 400
    assert broken.json()["error"]["code"] == "bad_request"


@override_settings(TELEGRAM_WEBHOOK_SECRET=SECRET)
def test_only_post_is_allowed() -> None:
    response = Client().get(URL, headers={HEADER: SECRET})

    assert response.status_code == 405


@override_settings(TELEGRAM_WEBHOOK_SECRET=SECRET)
def test_the_webhook_has_a_rate_limit_of_its_own(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(SimpleRateThrottle.THROTTLE_RATES, "telegram", "2/min")
    client = Client()

    statuses = [post(update(), client=client).status_code for _ in range(3)]
    # the site's own public limit is separate and untouched
    public = client.get("/api/v1/locations").status_code

    assert statuses == [200, 200, 429]
    assert public == 200


def test_the_webhook_is_not_part_of_the_public_api_contract() -> None:
    schema = Client().get("/api/v1/schema", {"format": "json"}).json()

    assert not [path for path in schema["paths"] if "telegram" in path]


# --- privacy ------------------------------------------------------------------------------


@override_settings(TELEGRAM_WEBHOOK_SECRET=SECRET)
@pytest.mark.usefixtures("locations")
def test_nothing_about_the_user_is_stored_or_logged(caplog: pytest.LogCaptureFixture) -> None:
    from django.db import connection

    caplog.set_level(logging.DEBUG)
    post(update("/loads Toshkent +998901234567", chat_id=99001))
    post(update("hello, call +998901234567", chat_id=99001))
    post(update("/start", chat_id=99001))

    for private in ("99001", "998901234567", "private_handle", "Private Name", SECRET):
        assert private not in caplog.text
    # no table gained a row from these requests, and none holds a trace of them
    with connection.cursor() as cursor:
        cursor.execute("SELECT count(*) FROM loads_load")
        assert cursor.fetchone() == (0,)


@override_settings(TELEGRAM_WEBHOOK_SECRET=SECRET)
@pytest.mark.usefixtures("locations")
def test_a_database_failure_is_a_500_so_that_telegram_delivers_the_message_again(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def broken(*args: object, **kwargs: object) -> None:
        raise RuntimeError("database is waking up")

    monkeypatch.setattr("apps.tgbot.service.load_page", broken)

    response = Client(raise_request_exception=False).post(
        URL,
        data=json.dumps(update("/loads")),
        content_type="application/json",
        headers={HEADER: SECRET},
    )

    assert response.status_code == 500
    assert "waking" not in response.content.decode()
