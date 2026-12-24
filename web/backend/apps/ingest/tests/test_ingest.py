import uuid
from datetime import timedelta
from decimal import Decimal
from typing import Any

import pytest
from django.db import IntegrityError, connection, transaction
from pytest_django.fixtures import DjangoCaptureOnCommitCallbacks

from apps.ingest.normalize import DEFAULT_LIFETIME
from apps.ingest.services import _INGEST_LOCK, DEDUP_WINDOW, IngestReport, expire_loads, ingest
from apps.ingest.tests.factories import NOW, make_record, ref
from apps.ingest.types import SourceLoad
from apps.loads.models import Load, LoadStatus

pytestmark = pytest.mark.usefixtures("locations")


def _run(records: list[SourceLoad], **kwargs: Any) -> IngestReport:
    return ingest(records, source="demo", now=NOW, **kwargs)


# --- the basics ------------------------------------------------------------------------


def test_a_record_becomes_a_load_with_codes_places_and_exact_numbers() -> None:
    report = _run(
        [
            make_record(
                "a",
                volume_m3=Decimal("33.5"),
                price_amount=Decimal("4500000"),
                price_currency="UZS",
                price_negotiable=True,
            )
        ]
    )

    load = Load.objects.select_related("origin", "destination").get()
    assert (report.received, report.created) == (1, 1)
    assert (load.origin.slug, load.destination.slug) == ("tashkent", "samarkand")
    assert load.cargo_type == "cement"
    assert load.truck_type == "fura"
    assert load.weight_tons == Decimal("20.00")
    assert load.volume_m3 == Decimal("33.50")
    assert (load.price_amount, load.price_currency, load.price_negotiable) == (
        Decimal("4500000.00"),
        "UZS",
        True,
    )
    assert load.status == LoadStatus.ACTIVE
    assert load.source == "demo"


def test_missing_values_stay_null_and_are_never_replaced_by_zero_or_a_guess() -> None:
    _run([make_record("a", cargo_type=None, truck_type=None, weight_tons=None)])

    load = Load.objects.get()
    assert load.weight_tons is None
    assert load.volume_m3 is None
    assert load.price_amount is None
    assert load.price_currency is None
    assert load.truck_type is None
    assert load.pickup_date is None
    assert load.parse_confidence is None
    assert load.cargo_type == "other"


def test_unrecognised_cargo_is_other_and_unrecognised_truck_is_null() -> None:
    _run([make_record("a", cargo_type="qizil baliq", truck_type="samolyot")])

    load = Load.objects.get()
    assert load.cargo_type == "other"
    assert load.truck_type is None


def test_a_load_without_an_expiry_lives_for_the_default_lifetime() -> None:
    _run([make_record("a")])

    load = Load.objects.get()
    assert load.expires_at == load.posted_at + DEFAULT_LIFETIME


def test_public_id_is_derived_from_the_source_reference() -> None:
    _run([make_record("a")])
    first = Load.objects.get().public_id
    Load.objects.all().delete()

    _run([make_record("a")])

    assert Load.objects.get().public_id == first
    assert isinstance(first, uuid.UUID)


# --- idempotency -----------------------------------------------------------------------


def test_ingesting_the_same_records_twice_creates_nothing_the_second_time() -> None:
    records = [make_record(i, weight_tons=Decimal(10 + i)) for i in range(5)]

    first = _run(records)
    second = _run(records)

    assert (first.created, first.already_ingested) == (5, 0)
    assert (second.created, second.already_ingested, second.duplicates) == (0, 5, 0)
    assert Load.objects.count() == 5


def test_the_same_reference_twice_in_one_batch_is_one_load() -> None:
    report = _run([make_record("a"), make_record("a")])

    assert (report.created, report.already_ingested) == (1, 1)
    assert Load.objects.count() == 1


def test_the_database_itself_refuses_a_second_load_with_the_same_reference() -> None:
    _run([make_record("a")])
    load = Load.objects.get()
    clone = Load.objects.get(pk=load.pk)
    clone.pk = None
    clone.public_id = uuid.uuid4()

    with pytest.raises(IntegrityError), transaction.atomic():
        clone.save()


def test_ingestion_takes_the_advisory_lock_so_two_ingesters_cannot_interleave() -> None:
    _run([make_record("a")])

    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT count(*) FROM pg_locks WHERE locktype = 'advisory' "
            "AND objid = %s AND pid = pg_backend_pid()",
            [_INGEST_LOCK],
        )
        assert cursor.fetchone() == (1,)


# --- de-duplication --------------------------------------------------------------------


def test_the_same_load_posted_again_within_the_window_is_one_load_with_a_repost_count() -> None:
    original = make_record("a", posted_at=NOW - timedelta(hours=10))
    repost = make_record("b", posted_at=NOW - timedelta(hours=5))

    report = _run([original, repost])

    load = Load.objects.get()
    assert (report.created, report.duplicates) == (1, 1)
    assert load.source_ref == original.source_ref
    assert load.repost_count == 1


def test_a_repost_arriving_in_a_later_run_raises_the_count_of_the_stored_load() -> None:
    _run([make_record("a", posted_at=NOW - timedelta(hours=10))])

    report = _run(
        [
            make_record("b", posted_at=NOW - timedelta(hours=5)),
            make_record("c", posted_at=NOW - timedelta(hours=4)),
        ]
    )

    assert (report.created, report.duplicates) == (0, 2)
    assert Load.objects.get().repost_count == 2


def test_the_window_edge_is_inclusive_and_one_minute_later_is_a_new_load() -> None:
    start = NOW - timedelta(hours=100)
    _run(
        [
            make_record("a", posted_at=start),
            make_record("edge", posted_at=start + DEDUP_WINDOW),
            make_record("late", posted_at=start + DEDUP_WINDOW + timedelta(minutes=1)),
        ]
    )

    assert Load.objects.count() == 2
    assert Load.objects.get(source_ref=ref("a")).repost_count == 1


def test_the_window_is_anchored_at_the_first_post_and_does_not_slide() -> None:
    start = NOW - timedelta(hours=100)
    # b is 30 h after a (a repost); c is 30 h after b but 60 h after a, so it is a new load.
    _run(
        [
            make_record("a", posted_at=start),
            make_record("b", posted_at=start + timedelta(hours=30)),
            make_record("c", posted_at=start + timedelta(hours=60)),
        ]
    )

    assert Load.objects.count() == 2
    assert Load.objects.get(source_ref=ref("a")).repost_count == 1
    assert Load.objects.get(source_ref=ref("c")).repost_count == 0


@pytest.mark.parametrize(
    "different",
    [
        {"weight_tons": Decimal("12")},
        {"cargo_type": "Un"},
        {"truck_type": "isuzu"},
        {"destination": "Buxoro"},
        {"origin": "Andijon"},
    ],
)
def test_a_post_that_differs_in_route_cargo_truck_or_weight_is_a_different_load(
    different: dict[str, object],
) -> None:
    _run([make_record("a"), make_record("b", **different)])

    assert Load.objects.count() == 2


def test_weights_that_round_to_the_same_tenth_of_a_tonne_are_the_same_load() -> None:
    _run(
        [
            make_record("a", weight_tons=Decimal("20.00")),
            make_record("b", weight_tons=Decimal("20.04")),
        ]
    )

    assert Load.objects.count() == 1


def test_the_result_does_not_depend_on_the_order_records_arrive_in() -> None:
    records = [make_record(i, posted_at=NOW - timedelta(hours=40 - 3 * i)) for i in range(8)]
    records += [make_record("x", weight_tons=Decimal("7"), posted_at=NOW - timedelta(hours=9))]

    _run(records)
    forward = dict(Load.objects.values_list("source_ref", "repost_count"))
    assert forward[ref(0)] == 7, "the test needs real reposts to say anything about order"
    Load.objects.all().delete()
    _run(list(reversed(records)))

    assert dict(Load.objects.values_list("source_ref", "repost_count")) == forward


def test_batching_does_not_change_what_is_stored_for_ordered_input() -> None:
    records = [make_record(i, posted_at=NOW - timedelta(hours=40 - 3 * i)) for i in range(8)]

    _run(records, batch_size=3)

    assert Load.objects.count() == 1
    assert Load.objects.get().repost_count == 7


# --- rejection -------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("overrides", "reason"),
    [
        ({"origin": "Atlantis"}, "unknown_origin"),
        ({"destination": None}, "missing_destination"),
        ({"destination": "Narnia"}, "unknown_destination"),
        ({"destination": "Тошкент"}, "same_place"),
        ({"posted_at": NOW + timedelta(hours=1)}, "posted_in_future"),
    ],
)
def test_a_record_that_cannot_be_trusted_is_rejected_with_a_reason_and_not_stored(
    overrides: dict[str, object], reason: str
) -> None:
    report = _run([make_record("bad", **overrides), make_record("good", destination="Buxoro")])

    assert dict(report.rejected) == {reason: 1}
    assert (report.received, report.created) == (2, 1)
    assert Load.objects.get().source_ref == ref("good")


def test_a_small_clock_difference_is_not_a_future_post() -> None:
    report = _run([make_record("a", posted_at=NOW + timedelta(minutes=3))])

    assert report.created == 1


# --- status and expiry -----------------------------------------------------------------


def test_a_load_that_is_already_over_is_stored_as_expired() -> None:
    _run([make_record("old", posted_at=NOW - timedelta(days=5))])

    assert Load.objects.get().status == LoadStatus.EXPIRED


def test_expire_loads_closes_what_ran_out_and_reports_exactly_those() -> None:
    _run(
        [
            make_record(
                "soon", posted_at=NOW - timedelta(hours=40), expires_at=NOW + timedelta(hours=1)
            ),
            make_record("later", destination="Buxoro", expires_at=NOW + timedelta(hours=30)),
        ]
    )

    assert expire_loads(NOW) == []

    expired = expire_loads(NOW + timedelta(hours=2))

    assert expired == [Load.objects.get(source_ref=ref("soon")).public_id]
    assert Load.objects.get(source_ref=ref("later")).status == LoadStatus.ACTIVE
    assert expire_loads(NOW + timedelta(hours=2)) == []


# --- events after commit ---------------------------------------------------------------


def test_the_created_callback_runs_only_after_the_transaction_commits(
    django_capture_on_commit_callbacks: DjangoCaptureOnCommitCallbacks,
) -> None:
    seen: list[list[Load]] = []

    with django_capture_on_commit_callbacks() as callbacks:
        _run([make_record("a"), make_record("b", destination="Buxoro")], on_created=seen.append)

        assert seen == []  # the load exists in the transaction, nobody has been told yet
        assert Load.objects.count() == 2

    assert len(callbacks) == 1
    callbacks[0]()
    assert sorted(load.source_ref for load in seen[0]) == sorted([ref("a"), ref("b")])


def test_nothing_is_announced_when_nothing_was_created(
    django_capture_on_commit_callbacks: DjangoCaptureOnCommitCallbacks,
) -> None:
    _run([make_record("a")])

    with django_capture_on_commit_callbacks() as callbacks:
        _run([make_record("a"), make_record("bad", origin="Atlantis")], on_created=lambda _: None)

    assert callbacks == []
