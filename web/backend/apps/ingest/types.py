"""What a data source hands to ingestion.

`SourceLoad` is the one contract between sources and the rest of the system. A source
that returns it can be swapped for another without touching the database, the API or the
frontend. Validation happens when the object is built, so by the time ingestion sees a
record its numbers are numbers and its dates have time zones.

Two fields are different from the rest: `raw_text` and `contact` are personal data. A
source may pass them (the original message is sometimes the only place a value can be
checked), but ingestion never stores or logs them. They are hidden from `repr()` and from
serialisation so that a stray `print(record)` or `record.model_dump()` cannot leak them.
"""

from datetime import date
from decimal import Decimal
from typing import Annotated, Literal, Self

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StringConstraints, model_validator

# 64 lowercase hex characters: a hash, never a message id or a chat id.
OpaqueRef = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]
PlaceText = Annotated[str, StringConstraints(min_length=1, max_length=200)]
LabelText = Annotated[str, StringConstraints(max_length=200)]


class SourceLoad(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", str_strip_whitespace=True)

    source_ref: OpaqueRef

    # Place names exactly as the source has them, in any script. Ingestion resolves them.
    origin: PlaceText
    destination: PlaceText | None = None

    # Free-text labels; ingestion turns them into codes (apps/loads/vocab.py).
    cargo_type: LabelText | None = None
    truck_type: LabelText | None = None

    weight_tons: Decimal | None = Field(default=None, gt=0, le=100, max_digits=7, decimal_places=2)
    volume_m3: Decimal | None = Field(default=None, gt=0, le=500, max_digits=7, decimal_places=2)

    price_amount: Decimal | None = Field(default=None, gt=0, max_digits=14, decimal_places=2)
    price_currency: Literal["UZS", "USD"] | None = None
    price_negotiable: bool = False

    pickup_date: date | None = None
    posted_at: AwareDatetime
    expires_at: AwareDatetime | None = None

    parse_confidence: float | None = Field(default=None, ge=0, le=1)

    # Personal data. Never stored, never logged, never serialised.
    raw_text: str | None = Field(default=None, max_length=5000, repr=False, exclude=True)
    contact: str | None = Field(default=None, max_length=255, repr=False, exclude=True)

    @model_validator(mode="after")
    def _price_and_currency_go_together(self) -> Self:
        if (self.price_amount is None) != (self.price_currency is None):
            raise ValueError("price_amount and price_currency must be given together")
        return self

    @model_validator(mode="after")
    def _expiry_is_after_posting(self) -> Self:
        if self.expires_at is not None and self.expires_at <= self.posted_at:
            raise ValueError("expires_at must be later than posted_at")
        return self
