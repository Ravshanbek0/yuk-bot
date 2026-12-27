"""`manage.py telegram_webhook`: what it sends to Telegram, with the network replaced."""

import io
import json
import urllib.error
import urllib.request
from typing import Any

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import override_settings

TOKEN = "123456:TEST-token-not-real"
SECRET = "a-long-random-secret_for-tests"
API = "https://lfm-api.example.onrender.com"
WEBAPP = "https://freight-map.example.app"


class FakeResponse(io.BytesIO):
    def __enter__(self) -> "FakeResponse":
        return self

    def __exit__(self, *args: object) -> None:
        self.close()


class Telegram:
    """Stands in for urlopen: records each call and answers like the Bot API."""

    def __init__(self, result: Any = True, *, error: urllib.error.URLError | None = None) -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.result = result
        self.error = error

    def __call__(self, request: Any, timeout: float) -> FakeResponse:
        if self.error:
            raise self.error
        method = request.full_url.rsplit("/", 1)[1]
        self.calls.append((method, json.loads(request.data)))
        return FakeResponse(json.dumps({"ok": True, "result": self.result}).encode())


@pytest.fixture
def telegram(monkeypatch: pytest.MonkeyPatch) -> Telegram:
    fake = Telegram()
    monkeypatch.setattr(urllib.request, "urlopen", fake)
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", TOKEN)
    return fake


def run(*args: str) -> str:
    out = io.StringIO()
    call_command("telegram_webhook", *args, stdout=out)
    return out.getvalue()


@override_settings(TELEGRAM_WEBHOOK_SECRET=SECRET, TELEGRAM_WEBAPP_URL=WEBAPP)
def test_set_registers_the_webhook_with_the_secret_and_the_menu_button(telegram: Telegram) -> None:
    output = run("set", "--api", API + "/")

    methods = [method for method, _ in telegram.calls]
    assert methods == ["setWebhook", "setChatMenuButton"]
    hook = telegram.calls[0][1]
    assert hook["url"] == API + "/api/v1/telegram/webhook"
    assert hook["secret_token"] == SECRET
    assert hook["allowed_updates"] == ["message"]  # nothing else is ever delivered
    assert hook["drop_pending_updates"] is True
    assert telegram.calls[1][1]["menu_button"]["web_app"]["url"] == WEBAPP
    assert API in output
    assert TOKEN not in output
    assert SECRET not in output


@override_settings(TELEGRAM_WEBHOOK_SECRET=SECRET, TELEGRAM_WEBAPP_URL="")
def test_without_a_web_app_address_no_menu_button_is_set(telegram: Telegram) -> None:
    output = run("set", "--api", API)

    assert [method for method, _ in telegram.calls] == ["setWebhook"]
    assert "no menu button" in output


@override_settings(TELEGRAM_WEBHOOK_SECRET=SECRET)
def test_set_refuses_an_address_telegram_cannot_call(telegram: Telegram) -> None:
    with pytest.raises(CommandError, match="https"):
        run("set", "--api", "http://localhost:8100")

    assert telegram.calls == []


@override_settings(TELEGRAM_WEBHOOK_SECRET="")
def test_set_refuses_to_register_a_webhook_the_server_would_not_accept(telegram: Telegram) -> None:
    with pytest.raises(CommandError, match="TELEGRAM_WEBHOOK_SECRET"):
        run("set", "--api", API)

    assert telegram.calls == []


def test_the_token_is_required_and_comes_from_the_environment_only(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)

    with pytest.raises(CommandError, match="TELEGRAM_BOT_TOKEN"):
        run("info")
    with pytest.raises(CommandError):  # there is no --token option to put one in history
        run("info", "--token", TOKEN)


def test_info_shows_where_telegram_sends_messages_and_the_last_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = Telegram(
        {
            "url": API + "/api/v1/telegram/webhook",
            "pending_update_count": 2,
            "last_error_message": "Wrong response from the webhook: 503 Service Unavailable",
        }
    )
    monkeypatch.setattr(urllib.request, "urlopen", fake)
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", TOKEN)

    output = run("info")

    assert API in output
    assert "pending updates: 2" in output
    assert "503" in output
    assert TOKEN not in output


def test_delete_removes_the_webhook(telegram: Telegram) -> None:
    run("delete")

    assert [method for method, _ in telegram.calls] == ["deleteWebhook"]


def test_a_refusal_from_telegram_is_reported_without_the_token(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    body = json.dumps({"ok": False, "description": "Unauthorized"}).encode()

    def refuse(request: Any, timeout: float) -> FakeResponse:
        raise urllib.error.HTTPError(request.full_url, 401, "Unauthorized", {}, io.BytesIO(body))  # type: ignore[arg-type]

    monkeypatch.setattr(urllib.request, "urlopen", refuse)
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", TOKEN)

    with pytest.raises(CommandError, match="Unauthorized") as caught:
        run("info")

    assert TOKEN not in str(caught.value)


def test_a_network_failure_is_reported_without_the_address(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = Telegram(error=urllib.error.URLError(f"cannot reach /bot{TOKEN}/getWebhookInfo"))
    monkeypatch.setattr(urllib.request, "urlopen", fake)
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", TOKEN)

    with pytest.raises(CommandError, match="Could not reach Telegram") as caught:
        run("info")

    assert TOKEN not in str(caught.value)
