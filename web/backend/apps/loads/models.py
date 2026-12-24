import uuid

from django.db import models
from django.db.models import F, Q

from apps.geo.models import Location
from apps.loads.vocab import CargoType, TruckType


class DataSource(models.TextChoices):
    # A BOT_DATABASE value is added when the real source is built; see docs/REAL_DATA.md.
    DEMO = "demo"


class Currency(models.TextChoices):
    UZS = "UZS"
    USD = "USD"


class LoadStatus(models.TextChoices):
    ACTIVE = "active"
    EXPIRED = "expired"
    CLOSED = "closed"


class Load(models.Model):
    """One freight load.

    Every column is a number, a date, a code or a link to a place. There is deliberately
    no text column: the web database cannot hold a phone number, a name or a message.
    Optional values are NULL when unknown, never zero and never a guess.
    """

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    source = models.CharField(max_length=20, choices=DataSource)
    # Opaque id of the record in its source: a hash, never a message or chat id.
    source_ref = models.CharField(max_length=64)

    origin = models.ForeignKey(Location, on_delete=models.PROTECT, related_name="outgoing_loads")
    destination = models.ForeignKey(
        Location, on_delete=models.PROTECT, related_name="incoming_loads"
    )

    cargo_type = models.CharField(max_length=30, choices=CargoType)
    weight_tons = models.DecimalField(max_digits=7, decimal_places=2, null=True)
    volume_m3 = models.DecimalField(max_digits=7, decimal_places=2, null=True)
    # NULL (not "") means the message did not say; the truck is never inferred.
    truck_type = models.CharField(  # noqa: DJ001
        max_length=20, choices=TruckType, null=True
    )

    price_amount = models.DecimalField(max_digits=14, decimal_places=2, null=True)
    price_currency = models.CharField(  # noqa: DJ001
        max_length=3, choices=Currency, null=True
    )
    price_negotiable = models.BooleanField(default=False)

    pickup_date = models.DateField(null=True)
    posted_at = models.DateTimeField()
    expires_at = models.DateTimeField()
    status = models.CharField(max_length=10, choices=LoadStatus, default=LoadStatus.ACTIVE)

    parse_confidence = models.FloatField(null=True)
    # Hash of route, cargo, weight and truck; see apps/ingest/normalize.py for the formula.
    fingerprint = models.CharField(max_length=64)
    # How many later copies of this load were folded into it.
    repost_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["source", "source_ref"], name="loads_unique_source_ref"
            ),
            models.CheckConstraint(
                condition=Q(weight_tons__isnull=True) | Q(weight_tons__gt=0),
                name="loads_weight_positive",
            ),
            models.CheckConstraint(
                condition=Q(volume_m3__isnull=True) | Q(volume_m3__gt=0),
                name="loads_volume_positive",
            ),
            models.CheckConstraint(
                condition=Q(price_amount__isnull=True) | Q(price_amount__gt=0),
                name="loads_price_positive",
            ),
            models.CheckConstraint(
                condition=(Q(price_amount__isnull=True) & Q(price_currency__isnull=True))
                | (Q(price_amount__isnull=False) & Q(price_currency__isnull=False)),
                name="loads_price_has_currency",
            ),
            models.CheckConstraint(
                condition=Q(expires_at__gt=F("posted_at")), name="loads_expires_after_posted"
            ),
            models.CheckConstraint(
                condition=~Q(origin=F("destination")), name="loads_route_has_two_places"
            ),
            models.CheckConstraint(
                condition=Q(parse_confidence__isnull=True)
                | (Q(parse_confidence__gte=0) & Q(parse_confidence__lte=1)),
                name="loads_confidence_in_range",
            ),
        ]
        indexes = [
            # Duplicate lookup during ingestion: same fingerprint, posted near a given time.
            models.Index(fields=["fingerprint", "posted_at"], name="loads_fingerprint_posted_idx"),
            # Expiry sweep: only active rows are ever searched, so index only those.
            models.Index(
                fields=["expires_at"],
                condition=Q(status="active"),
                name="loads_active_expires_idx",
            ),
            # Newest-first listing and keyset paging over history (status=all or expired):
            # without it Postgres scans and sorts the whole table. EXPLAIN on 104k rows:
            # 130 ms -> 0.7 ms (first page), 125 ms -> 4.4 ms (page deep in history).
            # The active-only list is served by the partial index above.
            models.Index(fields=["-posted_at", "-id"], name="loads_posted_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.origin_id} -> {self.destination_id} ({self.public_id})"
