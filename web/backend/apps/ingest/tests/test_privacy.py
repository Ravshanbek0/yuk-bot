"""Personal data must not reach the web database or its logs.

Two layers are tested. The detector (`apps/ingest/privacy.py`) is tested on many layouts.
The structure is tested end to end: records that carry phone numbers, handles and names
in every field that could hold them are ingested, then every table, every log line, every
API response and every event on the live stream is searched for those exact values.
"""

import logging
from decimal import Decimal
from typing import Any
from urllib.parse import quote

import pytest
import redis
from django.conf import settings
from django.test import Client

from apps.ingest.privacy import contains_personal_data, find_personal_data, redact
from apps.ingest.services import ingest
from apps.ingest.tests.factories import NOW, database_text, make_record
from apps.ingest.types import SourceLoad
from apps.loads.events import announce_created
from apps.loads.models import Load

PHONES = [
    "+998901234567",
    "+998 90 123 45 67",
    "+998-90-123-45-67",
    "+998.90.123.45.67",
    "+998 (90) 123-45-67",
    "+99890 123 45 67",
    "998901234567",
    "90 123 45 67",
    "90-123-45-67",
    "(90) 123-45-67",
    "90 1234567",
    "901234567",
    "tel:901234567",
    "tel.901234567",
    "8 (990) 123-45-67",
    "8-912-345-67-89",
    "+7 912 345 67 89",
    "+7(912)3456789",
    "+998 00 123 45 67",
]
HANDLES = ["@aziz_yuk", "@AzizDispetcher", "(@abc_def)", "@namuna_yuk_07"]
LINKS = [
    "t.me/aziz_yuk",
    "https://t.me/+AbCdEfGh",
    "http://example.com/x",
    "www.example.uz",
    "telegram.me/xyz",
    "wa.me/998901234567",
]


@pytest.mark.parametrize("phone", PHONES)
def test_a_phone_number_is_found_and_removed_in_every_layout(phone: str) -> None:
    text = f"Toshkent {phone} Samarqand"

    assert [item.kind for item in find_personal_data(text)] == ["phone"]
    redacted = redact(text)
    # The number goes; a label or bracket next to it ("tel:", "(") may stay.
    assert "[phone]" in redacted
    assert not any(character.isdigit() for character in redacted)
    assert "Toshkent" in redacted
    assert "Samarqand" in redacted


def test_numbers_on_lines_above_a_phone_do_not_swallow_part_of_it() -> None:
    # 4 + 4 + 9 digits in a row across lines: a detector that joins lines would stop at 15
    # digits and leave the last two digits of the phone number behind.
    redacted = redact("1500\n12.05\n00 123-45-67")

    assert redacted.endswith("[phone]")
    assert "67" not in redacted


@pytest.mark.parametrize("handle", HANDLES)
def test_a_telegram_handle_is_found_and_removed(handle: str) -> None:
    redacted = redact(f"Yuk bor {handle} yozing")

    assert "[handle]" in redacted
    assert handle.strip("()") not in redacted


def test_an_email_is_one_item_not_an_email_plus_a_handle() -> None:
    assert [item.kind for item in find_personal_data("aziz@example.com")] == ["email"]


@pytest.mark.parametrize("link", LINKS)
def test_a_link_is_found_and_removed(link: str) -> None:
    redacted = redact(f"Batafsil {link}")

    assert "[link]" in redacted
    assert link not in redacted


@pytest.mark.parametrize("text", ["20 tonna", "1500 USD", "12,5 t", "Tel 123456", "Toshkent", ""])
def test_ordinary_numbers_and_places_are_left_alone(text: str) -> None:
    assert not contains_personal_data(text)
    assert redact(text) == text


def test_names_cannot_be_detected_which_is_why_they_have_nowhere_to_be_stored() -> None:
    # Documented limit: "Aziz Karimov" is two ordinary words. The end-to-end tests below
    # prove that names do not reach the database anyway.
    assert find_personal_data("Aziz Karimov") == []


# --- end to end ------------------------------------------------------------------------

PHONE_DIGITS = "901234567"
NEEDLES = [
    PHONE_DIGITS,
    "998901234567",
    "90 123 45 67",
    "90-123-45-67",
    "+998",
    "@secret_dispatcher",
    "secret_dispatcher",
    "Karimov",
    "Aziz",
    "Подслушанная Группа",
    "t.me/",
    "lutfan",
]
RAW_TEXT = (
    "Toshkent - Samarqand\nSement 20 tonna fura\n"
    "Tel: +998 90 123 45 67 Aziz Karimov @secret_dispatcher t.me/secret_dispatcher\n"
    "Группа: Подслушанная Группа. lutfan qo'ng'iroq qiling"
)


def _hostile_record(label: str, **overrides: Any) -> SourceLoad:
    return make_record(
        label,
        raw_text=RAW_TEXT,
        contact="+998 90 123 45 67 (Aziz Karimov)",
        **overrides,
    )


def _assert_no_needle_in_database() -> None:
    for table, row in database_text():
        for needle in NEEDLES:
            assert needle not in row, f"{needle!r} found in table {table}"


@pytest.mark.usefixtures("locations")
def test_personal_data_in_any_field_does_not_reach_the_database_or_the_logs(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.DEBUG)
    records = [
        # carried only in raw_text and contact, which are dropped
        _hostile_record("a"),
        # typed into the fields that survive as a place, a cargo and a truck
        _hostile_record(
            "b",
            origin="Toshkent +998 90 123 45 67 @secret_dispatcher",
            destination="Samarqand (Aziz Karimov) t.me/secret_dispatcher",
            cargo_type="Sement 90 123 45 67 Aziz",
            truck_type="fura @secret_dispatcher",
            weight_tons=Decimal("18"),
        ),
        # a place that is only personal data cannot be resolved: rejected, not stored
        _hostile_record("c", origin="+998 90 123 45 67", destination="Samarqand"),
    ]

    report = ingest(records, source="demo", now=NOW)

    assert report.created == 2
    assert report.rejected["unknown_origin"] == 1
    _assert_no_needle_in_database()
    for needle in NEEDLES:
        assert needle not in caplog.text, f"{needle!r} found in the logs"
    assert caplog.records, "the ingestion run should have logged something"


@pytest.mark.usefixtures("locations")
def test_a_record_does_not_show_its_text_when_printed_or_dumped() -> None:
    record = _hostile_record("a")

    assert "secret_dispatcher" not in repr(record)
    assert "901234567" not in repr(record)
    assert "raw_text" not in record.model_dump()
    assert "contact" not in record.model_dump()


@pytest.mark.usefixtures("locations")
def test_a_stored_load_has_only_codes_numbers_dates_and_places() -> None:
    ingest([_hostile_record("a")], source="demo", now=NOW)

    load = Load.objects.get()
    text_fields = {
        field.name
        for field in Load._meta.get_fields()
        if getattr(field, "get_internal_type", lambda: "")() in {"CharField", "TextField"}
    }
    # Every text column is a controlled code or an opaque hash, never free text.
    assert text_fields <= {
        "source",
        "source_ref",
        "cargo_type",
        "truck_type",
        "price_currency",
        "status",
        "fingerprint",
    }
    assert load.cargo_type == "cement"
    assert load.truck_type == "fura"


# --- Phase 3: the API and the live stream --------------------------------------------------

_ENDPOINTS = [
    "/api/v1/loads?status=all&limit=100",
    "/api/v1/loads?status=all&origin=tashkent&destination=samarkand",
    "/api/v1/loads/map",
    "/api/v1/stats/overview",
    "/api/v1/stats/routes?days=90&limit=50",
    "/api/v1/locations",
    "/api/v1/locations?q=tosh",
    "/api/v1/locations?q=samar",
    "/api/v1/health",
]


@pytest.mark.usefixtures("locations")
def test_personal_data_reaches_no_api_response_no_stream_event_and_no_log(
    caplog: pytest.LogCaptureFixture,
    event_log: redis.Redis,
    django_capture_on_commit_callbacks: Any,
) -> None:
    caplog.set_level(logging.DEBUG)
    records = [
        _hostile_record("a"),
        _hostile_record(
            "b",
            origin="Toshkent +998 90 123 45 67 @secret_dispatcher",
            destination="Samarqand (Aziz Karimov) t.me/secret_dispatcher",
            cargo_type="Sement 90 123 45 67 Aziz",
            truck_type="fura @secret_dispatcher",
            weight_tons=Decimal("18"),
        ),
    ]
    with django_capture_on_commit_callbacks(execute=True):
        report = ingest(records, source="demo", now=NOW, on_created=announce_created)
    assert report.created == 2
    client = Client()
    public_ids = list(Load.objects.values_list("public_id", flat=True))

    responses = {url: client.get(url) for url in _ENDPOINTS}
    responses |= {f"/api/v1/loads/{pid}": client.get(f"/api/v1/loads/{pid}") for pid in public_ids}

    # the endpoints returned data, so the search below is not over empty answers
    assert responses["/api/v1/loads?status=all&limit=100"].json()["results"]
    assert all(r.status_code == 200 for r in responses.values())
    for url, response in responses.items():
        body = response.content.decode()
        for needle in NEEDLES:
            assert needle not in body, f"{needle!r} found in the response of {url}"

    # every event published for those loads
    published = str(event_log.xrange(settings.EVENT_STREAM_KEY))
    assert "load.created" in published
    for needle in NEEDLES:
        assert needle not in published, f"{needle!r} found on the event stream"

    for needle in NEEDLES:
        assert needle not in caplog.text, f"{needle!r} found in the logs"


@pytest.mark.usefixtures("locations")
def test_what_a_visitor_types_is_never_logged_even_when_it_is_refused(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.DEBUG)
    client = Client()
    typed = "+998 90 123 45 67 @secret_dispatcher Aziz Karimov"

    # a search box and filter boxes are the one place a visitor can type a phone number
    for url in (
        f"/api/v1/locations?q={quote(typed)}",
        f"/api/v1/loads?origin={quote(typed)}",
        f"/api/v1/loads?cargo_type={quote(typed)}",
        f"/api/v1/loads?cursor={quote(typed)}",
        f"/api/v1/loads/stream?last_event_id={quote(typed)}",
        f"/api/v1/loads/{quote(typed)}",
    ):
        assert client.get(url).status_code in {200, 400, 404}

    for needle in NEEDLES:
        assert needle not in caplog.text, f"{needle!r} was written to the logs"
