"""What the bot answers. The place and load data is the same demo data the site shows."""

import logging
from datetime import timedelta
from decimal import Decimal
from typing import Any

import pytest
from django.test import override_settings
from django.utils import timezone

from apps.loads.tests.factories import make_load
from apps.tgbot import service

WEBAPP = "https://freight-map.example.app"
CHAT = 424242


def message(
    text: str, *, language: str | None = "uz", chat_type: str = "private"
) -> dict[str, Any]:
    sender: dict[str, Any] = {"id": 7, "first_name": "Someone", "username": "someone_handle"}
    if language:
        sender["language_code"] = language
    return {
        "update_id": 1,
        "message": {
            "message_id": 5,
            "from": sender,
            "chat": {"id": CHAT, "type": chat_type},
            "text": text,
        },
    }


def ask(text: str, **kwargs: Any) -> dict[str, Any]:
    reply = service.handle_update(message(text, **kwargs))
    assert reply is not None
    return reply


# --- reading what Telegram sent -----------------------------------------------------------


def test_a_private_text_message_is_read_with_its_language() -> None:
    incoming = service.read_message(message("hello", language="ru-RU"))

    assert incoming == service.Incoming(CHAT, "hello", "ru")


@pytest.mark.parametrize(
    "update",
    [
        {},
        {"message": "text"},
        {"message": {"chat": {"id": 1, "type": "private"}}},  # a photo, a sticker: no text
        {"message": {"chat": {"id": 1, "type": "private"}, "text": 5}},
        {"message": {"chat": {"id": True, "type": "private"}, "text": "/start"}},
        {"message": {"chat": {"id": "1", "type": "private"}, "text": "/start"}},
        {"message": {"chat": {"id": 1, "type": "group"}, "text": "/start"}},
        {"edited_message": {"chat": {"id": 1, "type": "private"}, "text": "/start"}},
        {"callback_query": {"id": "1"}},
    ],
)
def test_anything_else_is_ignored(update: dict[str, Any]) -> None:
    assert service.read_message(update) is None
    assert service.handle_update(update) is None


def test_a_very_long_text_is_cut_before_it_is_used() -> None:
    incoming = service.read_message(message("x" * 10_000))

    assert incoming is not None
    assert len(incoming.text) == service.MAX_TEXT_LENGTH


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("/loads", ("loads", "")),
        ("/loads Toshkent - Samarqand", ("loads", "Toshkent - Samarqand")),
        ("/LOADS@SomeBot  Toshkent ", ("loads", "Toshkent")),
        ("/start", ("start", "")),
        ("hello there", ("", "hello there")),
        ("   ", ("", "")),
    ],
)
def test_a_command_is_split_from_its_arguments(text: str, expected: tuple[str, str]) -> None:
    assert service.parse_command(text) == expected


@pytest.mark.parametrize(
    ("args", "expected"),
    [
        ("Toshkent - Samarqand", ("Toshkent", "Samarqand")),
        ("Toshkent → Samarqand", ("Toshkent", "Samarqand")),
        ("Toshkent->Samarqand", ("Toshkent", "Samarqand")),
        ("Toshkent>Samarqand", ("Toshkent", "Samarqand")),
        ("Toshkent — Samarqand", ("Toshkent", "Samarqand")),
        ("Toshkent – Samarqand", ("Toshkent", "Samarqand")),
        ("- Samarqand", ("", "Samarqand")),
        ("Toshkent", ("Toshkent", "")),
        ("Ust-Kamenogorsk", ("Ust-Kamenogorsk", "")),  # a hyphen inside a name is not a route
        ("", ("", "")),
    ],
)
def test_a_route_is_two_places_around_a_separator(args: str, expected: tuple[str, str]) -> None:
    assert service.split_route(args) == expected


# --- /start and /help ---------------------------------------------------------------------


@override_settings(TELEGRAM_WEBAPP_URL=WEBAPP)
def test_start_greets_in_the_users_language_and_opens_the_site_as_a_web_app() -> None:
    reply = ask("/start", language="en")

    assert reply["method"] == "sendMessage"
    assert reply["chat_id"] == CHAT
    assert reply["parse_mode"] == "HTML"
    assert "Live Freight Map" in reply["text"]
    assert "Demo data" in reply["text"]  # the data is always said to be a demo
    button = reply["reply_markup"]["inline_keyboard"][0][0]
    assert button == {"text": "Open the map", "web_app": {"url": WEBAPP}}


@pytest.mark.parametrize(
    ("language", "word"), [("uz", "Demo maʼlumotlar"), ("ru", "Демо-данные"), ("en", "Demo data")]
)
def test_the_demo_notice_is_in_every_language(language: str, word: str) -> None:
    assert word in ask("/help", language=language)["text"]


def test_without_a_web_app_address_there_is_no_button() -> None:
    reply = ask("/start")  # TELEGRAM_WEBAPP_URL is empty in tests

    assert "reply_markup" not in reply


@override_settings(TELEGRAM_WEBAPP_URL=WEBAPP)
def test_text_that_is_not_a_command_gets_the_list_of_commands() -> None:
    reply = ask("salom, yuk bormi?")

    assert "/loads" in reply["text"]
    assert "salom" not in reply["text"]  # what the user typed is never echoed back
    assert reply["reply_markup"]["inline_keyboard"][0][0]["web_app"]["url"] == WEBAPP


def test_an_unknown_language_falls_back_to_uzbek() -> None:
    assert "Demo maʼlumotlar" in ask("/help", language="de")["text"]
    assert "Demo maʼlumotlar" in ask("/help", language=None)["text"]


# --- /loads -------------------------------------------------------------------------------


@pytest.mark.usefixtures("locations")
def test_loads_lists_the_newest_active_ones_with_what_a_driver_needs() -> None:
    now = timezone.now()
    make_load(
        "a",
        posted_at=now - timedelta(minutes=12),
        weight_tons=Decimal("20.00"),
        price_amount=Decimal("2500000"),
        price_currency="UZS",
    )
    make_load("old", posted_at=now - timedelta(hours=5), origin="samarkand", destination="tashkent")

    text = ask("/loads")["text"]

    assert text.index("Toshkent → Samarqand") < text.index("Samarqand → Toshkent")  # newest first
    assert "Sement · 20 t · Fura · 12 daq oldin · 2 500 000 UZS" in text
    assert "5 soat oldin" in text
    assert "Oxirgi yuklar" in text
    assert "Demo maʼlumotlar" in text


@pytest.mark.usefixtures("locations")
@override_settings(TELEGRAM_WEBAPP_URL=WEBAPP)
def test_loads_names_places_and_cargo_in_the_users_language() -> None:
    make_load("a", cargo_type="fertilizer", truck_type="refrigerator")

    russian = ask("/loads", language="ru")
    english = ask("/loads", language="en")

    assert "Ташкент → Самарканд" in russian["text"]
    assert "Удобрения" in russian["text"]
    assert "Рефрижератор" in russian["text"]
    assert "Tashkent → Samarkand" in english["text"]
    assert "Fertilizer" in english["text"]
    assert english["reply_markup"]["inline_keyboard"][0][0]["text"] == "See them all on the map"


@pytest.mark.usefixtures("locations")
def test_loads_shows_at_most_five_and_never_an_expired_one() -> None:
    now = timezone.now()
    for i in range(7):
        make_load(i, posted_at=now - timedelta(minutes=i + 1))
    make_load("gone", posted_at=now, status="expired", expires_at=now + timedelta(hours=1))
    make_load("lapsed", posted_at=now, expires_at=now + timedelta(seconds=1))
    # `lapsed` is still active in the table but past its time by the time we ask
    reply = service.handle_update(message("/loads"), now=now + timedelta(minutes=1))

    assert reply is not None
    assert reply["text"].count("→") == service.LOAD_LIMIT


@pytest.mark.usefixtures("locations")
def test_a_value_that_is_missing_is_left_out_not_made_up() -> None:
    make_load("a", weight_tons=None, truck_type=None, price_amount=None, price_currency=None)

    text = ask("/loads", language="en")["text"]

    assert "Cement · " in text
    assert " t ·" not in text
    assert "UZS" not in text
    assert "Semi-trailer" not in text


@pytest.mark.usefixtures("locations")
def test_a_negotiable_price_is_said_so() -> None:
    make_load("a", price_amount=None, price_currency=None, price_negotiable=True)

    assert "kelishiladi" in ask("/loads")["text"]


@pytest.mark.usefixtures("locations")
def test_prices_keep_their_cents_only_when_there_are_any() -> None:
    make_load("a", price_amount=Decimal("1250.50"), price_currency="USD")

    assert "1 250.50 USD" in ask("/loads")["text"]


@pytest.mark.usefixtures("locations")
def test_a_route_filters_by_both_places_whatever_language_they_are_typed_in() -> None:
    make_load("ts")
    make_load("st", origin="samarkand", destination="tashkent")
    make_load("tb", destination="bukhara")

    typed = [
        "/loads Toshkent - Samarqand",
        "/loads Ташкент → Самарканд",
        "/loads tashkent > samarkand",
    ]

    for command in typed:
        text = ask(command)["text"]
        assert text.count("→") == 1, command  # exactly one load
        assert "Toshkent → Samarqand" in text, command


@pytest.mark.usefixtures("locations")
def test_a_single_place_means_loads_leaving_it_and_a_leading_separator_means_arriving() -> None:
    make_load("ts")
    make_load("st", origin="samarkand", destination="tashkent")

    leaving = ask("/loads Toshkent")["text"]
    arriving = ask("/loads - Toshkent")["text"]

    assert "Toshkent → Samarqand" in leaving
    assert "Samarqand → Toshkent" not in leaving
    assert "Samarqand → Toshkent" in arriving
    assert "Toshkent → Samarqand" not in arriving


@pytest.mark.usefixtures("locations")
@override_settings(TELEGRAM_WEBAPP_URL=WEBAPP)
def test_a_route_with_no_loads_says_so_and_still_offers_the_map() -> None:
    reply = ask("/loads Toshkent - Nukus")

    assert "Hozircha mos yuk yoʻq" in reply["text"]
    assert reply["reply_markup"]["inline_keyboard"][0][0]["web_app"]["url"] == WEBAPP


@pytest.mark.usefixtures("locations")
@pytest.mark.parametrize("typed", ["Atlantis", "x", "!!!", "Toshkent - Atlantis"])
def test_an_unknown_place_is_explained_without_repeating_it(typed: str) -> None:
    text = ask(f"/loads {typed}")["text"]

    assert "Joy topilmadi" in text
    assert "Atlantis" not in text.replace("Joy topilmadi", "")


@pytest.mark.usefixtures("locations")
def test_apostrophes_in_place_names_are_left_as_they_are() -> None:
    # `html.escape` would turn ' into &#x27;, which Telegram's HTML mode may not read as one.
    make_load("a", origin="margilan", destination="tashkent")

    text = ask("/loads")["text"]

    assert "Marg'ilon → Toshkent" in text
    assert "&#x27;" not in text
    assert "&quot;" not in text


@pytest.mark.usefixtures("locations")
def test_text_from_a_load_cannot_inject_markup() -> None:
    load = make_load("a")
    load.origin.name_uz = "<b>Evil</b> & co"

    text = service._load_text(load, "uz", timezone.now())

    assert "&lt;b&gt;Evil&lt;/b&gt; &amp; co" in text
    assert "<b>Evil</b>" not in text


# --- privacy ------------------------------------------------------------------------------


@pytest.mark.usefixtures("locations")
def test_what_the_user_said_and_who_they_are_never_reach_a_log(
    caplog: pytest.LogCaptureFixture,
) -> None:
    make_load("a")
    caplog.set_level(logging.DEBUG)

    ask("/loads Toshkent +998901234567 secret-word")
    ask("my phone is +998901234567")

    logged = caplog.text
    assert "command=loads" in logged
    assert "command=other" in logged
    for private in ("998901234567", "secret-word", "someone_handle", "Someone", str(CHAT)):
        assert private not in logged


# --- the demo clock -----------------------------------------------------------------------


@pytest.mark.usefixtures("locations")
@pytest.mark.parametrize(
    ("clock", "text", "checked"),
    [
        ("inprocess", "/loads", True),
        ("inprocess", "/loads Toshkent", True),
        ("inprocess", "/start", False),  # nothing to read, so nothing to wake
        ("celery", "/loads", False),  # a worker keeps the demo current
    ],
)
def test_after_a_pause_the_demo_is_caught_up_before_loads_are_listed(
    monkeypatch: pytest.MonkeyPatch, clock: str, text: str, checked: bool
) -> None:
    calls: list[str] = []
    monkeypatch.setattr(service, "check_now", lambda: calls.append("check"))

    with override_settings(DEMO_CLOCK=clock):
        ask(text)

    assert bool(calls) is checked
