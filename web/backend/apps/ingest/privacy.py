"""Personal-data detection and redaction.

This is the second line of defence. The first is structural: the web database has no
free-text column, so a phone number or a name has nowhere to be stored (see
apps/loads/models.py). This module covers the places where text still passes through
ingestion on its way to becoming a code or a place: it removes personal data from that
text before it is looked up, and it is the tool the privacy tests use.

What it finds: phone numbers in any common layout, Telegram handles, e-mail addresses
and links. What it cannot find: personal names. A name is just words, and no pattern
tells "Aziz" from "Samarqand". Names are kept out of the database by the structure
above, not by this module, and the privacy test proves it with names in the input.
"""

import re
from dataclasses import dataclass
from typing import Final

# A phone number is a run of 7 to 15 digits, possibly split by spaces, dots, dashes or
# brackets, possibly starting with +. Letters may touch it ("tel901234567", "tel.90 123").
# It is deliberately broad: wrongly hiding an ordinary number in a log line costs
# nothing, missing a phone number does. The separators do not include a line break: a
# number is written on one line, and joining digits across lines makes a run longer than
# 15 digits that stops short and leaves the end of a real phone number behind.
_PHONE: Final = re.compile(r"(?<!\d)\+?\d(?:[ \t\u00a0().\-–—/]{0,3}\d){6,14}(?!\d)")
_EMAIL: Final = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_LINK: Final = re.compile(
    r"(?:https?://|www\.|t\.me/|telegram\.me/|wa\.me/)\S+|\b\w+\.(?:me|uz|ru|com)/\S+",
    re.IGNORECASE,
)
_HANDLE: Final = re.compile(r"(?<![\w@])@[A-Za-z][A-Za-z0-9_]{3,31}")

_MIN_PHONE_DIGITS: Final = 7
_MAX_PHONE_DIGITS: Final = 15


@dataclass(frozen=True)
class PersonalData:
    kind: str  # "phone", "email", "link" or "handle"
    start: int
    end: int


def find_personal_data(text: str) -> list[PersonalData]:
    """Every phone number, e-mail, link and handle in `text`, in order of position."""
    found: list[PersonalData] = []
    # Longest-claim order: an e-mail contains a handle-like tail and a link can contain
    # digits, so the broader patterns claim their span first.
    for kind, pattern in (
        ("email", _EMAIL),
        ("link", _LINK),
        ("phone", _PHONE),
        ("handle", _HANDLE),
    ):
        for match in pattern.finditer(text):
            if (
                kind == "phone"
                and not _MIN_PHONE_DIGITS <= _digit_count(match.group()) <= _MAX_PHONE_DIGITS
            ):
                continue
            if any(match.start() < other.end and other.start < match.end() for other in found):
                continue
            found.append(PersonalData(kind, match.start(), match.end()))
    return sorted(found, key=lambda item: item.start)


def contains_personal_data(text: str) -> bool:
    return bool(find_personal_data(text))


def redact(text: str) -> str:
    """Replace personal data with a neutral marker, e.g. `Toshkent [phone]`."""
    pieces: list[str] = []
    cursor = 0
    for item in find_personal_data(text):
        pieces.append(text[cursor : item.start])
        pieces.append(f"[{item.kind}]")
        cursor = item.end
    pieces.append(text[cursor:])
    return "".join(pieces)


def _digit_count(text: str) -> int:
    return sum(character.isdigit() for character in text)
