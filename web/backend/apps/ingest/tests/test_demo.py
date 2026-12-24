"""The demo generator and the `seed_demo` command."""

import re
from collections import Counter
from datetime import timedelta
from io import StringIO

import pytest
from django.core.management import call_command
from django.db.models import Count
from django.db.models.functions import ExtractIsoWeekDay

from apps.ingest.privacy import find_personal_data, redact
from apps.ingest.services import ingest
from apps.ingest.sources import get_source
from apps.ingest.sources.demo import DemoConfig, DemoGenerator, DemoSource
from apps.ingest.sources.demo.messages import FAKE_HANDLE_PREFIX, FAKE_NAMES
from apps.ingest.tests.factories import NOW, database_text
from apps.ingest.types import SourceLoad
from apps.loads.models import Load, LoadStatus

SMALL = DemoConfig(seed=7, days=14, loads_per_day=60)


@pytest.fixture(scope="module")
def small_posts() -> list[SourceLoad]:
    return DemoGenerator(SMALL, NOW).loads()


# --- the generator on its own (no database) ---------------------------------------------


def test_same_seed_and_time_give_the_same_posts_in_the_same_order(
    small_posts: list[SourceLoad],
) -> None:
    assert DemoGenerator(SMALL, NOW).loads() == small_posts


def test_a_different_seed_gives_different_posts(small_posts: list[SourceLoad]) -> None:
    other = DemoGenerator(DemoConfig(seed=8, days=14, loads_per_day=60), NOW).loads()

    assert {post.source_ref for post in other}.isdisjoint({post.source_ref for post in small_posts})


def test_posts_are_relative_to_now_and_never_in_the_future(small_posts: list[SourceLoad]) -> None:
    assert min(post.posted_at for post in small_posts) >= NOW - timedelta(days=SMALL.days)
    assert max(post.posted_at for post in small_posts) <= NOW
    later = DemoGenerator(SMALL, NOW + timedelta(days=30)).loads()
    assert min(post.posted_at for post in later) > NOW


def test_every_reference_is_unique_and_the_list_is_in_time_order(
    small_posts: list[SourceLoad],
) -> None:
    assert len({post.source_ref for post in small_posts}) == len(small_posts)
    times = [post.posted_at for post in small_posts]
    assert times == sorted(times)


def test_demo_contacts_are_obviously_fake_phone_numbers(small_posts: list[SourceLoad]) -> None:
    for post in small_posts:
        digits = re.sub(r"\D", "", post.contact or "")
        # Operator code 00 is the project's marker for a made-up number.
        assert digits.removeprefix("998").startswith("00"), post.contact


def test_demo_names_and_handles_are_obviously_fake(small_posts: list[SourceLoad]) -> None:
    names = [name.casefold() for group in FAKE_NAMES.values() for name in group]
    for post in small_posts:
        text = (post.raw_text or "").casefold()
        assert any(name in text for name in names), post.raw_text
        for handle in re.findall(r"@\w+", text):
            assert handle.startswith(FAKE_HANDLE_PREFIX), handle


def test_the_privacy_filter_removes_every_generated_phone_number_completely(
    small_posts: list[SourceLoad],
) -> None:
    for post in small_posts:
        text = post.raw_text or ""
        redacted = redact(text)
        assert "phone" in {item.kind for item in find_personal_data(text)}, text
        assert (post.contact or "") not in redacted
        # No part of the number may survive, not even its last six digits.
        tail = re.sub(r"\D", "", post.contact or "")[-6:]
        assert tail not in re.sub(r"\D", "", redacted), (text, redacted)


def test_messages_come_in_three_scripts(small_posts: list[SourceLoad]) -> None:
    def script(text: str) -> str:
        if re.search(r"[ўқғҳ]", text.casefold()):
            return "uz_cyrl"
        return "cyrillic" if re.search(r"[а-я]", text.casefold()) else "latin"

    counts = Counter(script(post.raw_text or "") for post in small_posts)

    assert counts["latin"] > 0
    assert counts["uz_cyrl"] > 0
    assert counts["cyrillic"] > 0


def test_the_demo_source_is_found_by_name_and_is_the_only_one() -> None:
    assert isinstance(get_source("demo"), DemoSource)
    with pytest.raises(ValueError, match="telegram"):
        get_source("telegram")


# --- ingesting the generated data (database) ---------------------------------------------


@pytest.mark.usefixtures("locations")
def test_every_generated_place_and_cargo_is_understood_by_ingestion(
    small_posts: list[SourceLoad],
) -> None:
    report = ingest(small_posts, source="demo", now=NOW)

    assert report.rejected_total == 0, dict(report.rejected)
    assert report.created + report.duplicates == len(small_posts)
    assert report.duplicates > 0
    assert Load.objects.filter(status=LoadStatus.ACTIVE).count() > 0
    assert not Load.objects.filter(expires_at__lte=NOW, status=LoadStatus.ACTIVE).exists()


@pytest.mark.usefixtures("locations")
def test_a_demo_run_leaves_none_of_its_fake_personal_data_in_any_table(
    small_posts: list[SourceLoad],
) -> None:
    ingest(small_posts, source="demo", now=NOW)
    needles = {re.sub(r"\D", "", post.contact or "") for post in small_posts}
    needles |= {name for group in FAKE_NAMES.values() for name in group}
    needles |= {"namuna_yuk_", "Karimov"}

    needles.discard("")
    for table, row in database_text():
        for needle in needles:
            assert needle not in row, f"{needle!r} found in {table}"


@pytest.mark.usefixtures("locations")
def test_traffic_is_uneven_across_corridors_and_across_the_week() -> None:
    ingest(
        DemoGenerator(DemoConfig(seed=3, days=28, loads_per_day=250), NOW).loads(),
        source="demo",
        now=NOW,
    )
    total = Load.objects.count()

    corridors = sorted(
        Load.objects.values("origin", "destination")
        .annotate(n=Count("id"))
        .values_list("n", flat=True),
        reverse=True,
    )
    assert sum(corridors[:10]) / total > 0.08, "a few corridors should be clearly busy"
    assert sum(1 for n in corridors if n <= 3) > len(corridors) / 3, (
        "many corridors should be quiet"
    )

    by_weekday = dict(
        Load.objects.annotate(day=ExtractIsoWeekDay("posted_at"))
        .values_list("day")
        .annotate(n=Count("id"))
    )
    assert by_weekday[7] < by_weekday[2] * 0.7, "Sunday should be much quieter than Tuesday"


# --- the command -------------------------------------------------------------------------

ARGS = ["--days", "5", "--loads-per-day", "40", "--now", "2026-12-24T12:00:00+00:00"]


def _seed(*extra: str) -> str:
    out = StringIO()
    call_command("seed_demo", *ARGS, *extra, stdout=out)
    return out.getvalue()


@pytest.mark.django_db
def test_seed_demo_fills_the_database_and_says_how_much() -> None:
    output = _seed()

    assert Load.objects.count() > 100
    assert "loads created" in output
    assert "active" in output


@pytest.mark.django_db
def test_running_seed_demo_again_changes_nothing() -> None:
    _seed()
    before = sorted(Load.objects.values_list("public_id", "repost_count"))

    output = _seed()

    assert "already there" in output
    assert sorted(Load.objects.values_list("public_id", "repost_count")) == before


@pytest.mark.django_db
def test_reset_demo_rebuilds_exactly_the_same_dataset_for_the_same_time() -> None:
    _seed()
    before = sorted(
        Load.objects.values_list("public_id", "source_ref", "repost_count", "posted_at")
    )

    output = _seed("--reset")

    assert "Removed" in output
    assert (
        sorted(Load.objects.values_list("public_id", "source_ref", "repost_count", "posted_at"))
        == before
    )


@pytest.mark.django_db
def test_reset_demo_moves_the_whole_dataset_to_the_new_now() -> None:
    _seed()
    first_newest = Load.objects.order_by("-posted_at").values_list("posted_at", flat=True)[0]

    out = StringIO()
    call_command(
        "seed_demo",
        "--days",
        "5",
        "--loads-per-day",
        "40",
        "--reset",
        "--now",
        "2026-12-30T12:00:00+00:00",
        stdout=out,
    )

    newest = Load.objects.order_by("-posted_at").values_list("posted_at", flat=True)[0]
    assert newest - first_newest > timedelta(days=4)
