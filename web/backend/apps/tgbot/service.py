"""The bot's brain: a Telegram update in, the message to send back (or nothing) out.

No network and no storage. A user's message is read, answered and forgotten: the chat id, the
sender and the text are never written to the database or to a log (rule 2 of CLAUDE.md), and
the text is only ever used as a place name to look up, never as an instruction.

What the bot can do is deliberately small: greet and open the site as a Telegram Web App, and
list demo loads from the same tables the site reads, optionally for one place or one route.
"""

import html
import logging
import re
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Any

from django.conf import settings
from django.utils import timezone

from apps.geo.models import Location
from apps.geo.normalize import normalize_name
from apps.geo.services.search import suggest_locations
from apps.ingest.middleware import check_now
from apps.loads.models import Load
from apps.loads.services.queries import filtered_loads, load_page
from apps.tgbot import texts

logger = logging.getLogger(__name__)

LOAD_LIMIT = 5
MIN_PLACE_LENGTH = 2
MAX_PLACE_LENGTH = 40
MAX_TEXT_LENGTH = 500
KNOWN_COMMANDS = ("start", "help", "loads")


def escape(text: str) -> str:
    """Telegram's HTML mode knows only `&lt;`, `&gt;`, `&amp;` and `&quot;`. Quotes need no escaping
    in text, and place names are full of apostrophes (Marg'ilon), so only `& < >` are escaped."""
    return html.escape(text, quote=False)


# "A - B", "A → B", "A > B", "A — B" and "A – B" all mean a route. A bare hyphen inside a word
# ("Ust-Kamenogorsk") is not a separator; a hyphen needs a space after it.
_ROUTE_SEPARATOR = re.compile(r"\s*(?:→|->|>|—|–)\s*|(?:^|\s+)-\s+")


@dataclass(frozen=True)
class Incoming:
    chat_id: int
    text: str
    language: str


def read_message(update: dict[str, Any]) -> Incoming | None:
    """The text message of a private chat, or None for anything else (groups, photos, edits).

    A Telegram update is JSON that anyone who knows the secret can send, so every field is
    checked for its type before it is used.
    """
    message = update.get("message")
    if not isinstance(message, dict):
        return None
    chat, text = message.get("chat"), message.get("text")
    if not isinstance(chat, dict) or not isinstance(text, str):
        return None
    chat_id = chat.get("id")
    if chat.get("type") != "private" or not isinstance(chat_id, int) or isinstance(chat_id, bool):
        return None
    sender = message.get("from")
    code = sender.get("language_code") if isinstance(sender, dict) else None
    return Incoming(chat_id, text[:MAX_TEXT_LENGTH], texts.pick_language(code))


def parse_command(text: str) -> tuple[str, str]:
    """("loads", "Toshkent - Samarqand") for "/loads@SomeBot Toshkent - Samarqand"; ("", text)
    when the text is not a command."""
    parts = text.strip().split(maxsplit=1)
    if not parts or not parts[0].startswith("/"):
        return "", text.strip()
    name = parts[0][1:].split("@")[0].lower()
    return name, parts[1].strip() if len(parts) > 1 else ""


def split_route(args: str) -> tuple[str, str]:
    """(origin, destination) as typed; either may be empty."""
    parts = _ROUTE_SEPARATOR.split(args.strip(), maxsplit=1)
    return parts[0].strip(), parts[1].strip() if len(parts) == 2 else ""


def find_place(typed: str) -> Location | None:
    """The place the site's own search would put first for this text."""
    query = typed.strip()[:MAX_PLACE_LENGTH]
    # Text with no letters in it ("!!!") normalises to nothing, and the search would then
    # answer with every region centre instead of "not found".
    if len(normalize_name(query)) < MIN_PLACE_LENGTH:
        return None
    found = suggest_locations(query, 1)
    return found[0].location if found else None


def handle_update(update: dict[str, Any], now: datetime | None = None) -> dict[str, Any] | None:
    """The reply as a Telegram Bot API method call (it is sent back as the webhook's answer),
    or None when there is nothing to say."""
    incoming = read_message(update)
    if incoming is None:
        return None
    name, args = parse_command(incoming.text)
    # Only the command's name is logged, never who sent it or what else the text said.
    logger.info("telegram command=%s", name if name in KNOWN_COMMANDS else "other")

    language = incoming.language
    t = texts.MESSAGES[language]
    if name == "loads":
        return _loads_reply(incoming, args, now or timezone.now())
    if name == "start":
        body = f"{t['intro']}\n\n{t['commands']}\n\n{t['demo']}"
    else:  # /help, and anything else that is not understood
        body = f"{t['commands']}\n\n{t['demo']}"
    return _send(incoming, body, "open_map")


def _loads_reply(incoming: Incoming, args: str, now: datetime) -> dict[str, Any]:
    if settings.DEMO_CLOCK == "inprocess":
        # Same as for the site's own data requests: after a pause with nobody watching, the demo
        # loads are moved forward first, or this list would be empty (they all expired).
        check_now()
    language = incoming.language
    t = texts.MESSAGES[language]
    filters: dict[str, Any] = {}
    origin_text, destination_text = split_route(args)
    for key, typed in (("origin", origin_text), ("destination", destination_text)):
        if not typed:
            continue
        place = find_place(typed)
        if place is None:
            return _send(incoming, t["place_not_found"], None)
        filters[key] = place.slug

    loads = load_page(filtered_loads(filters, now), limit=LOAD_LIMIT).items
    if not loads:
        return _send(incoming, f"{t['none']}\n\n{t['demo']}", "open_map")
    title = t["title_route"] if filters else t["title"]
    lines = [_load_text(load, language, now) for load in loads]
    body = "\n\n".join([f"<b>{escape(title)}</b>", *lines, t["demo"]])
    return _send(incoming, body, "open_map_all")


def _send(incoming: Incoming, text: str, button: str | None) -> dict[str, Any]:
    reply: dict[str, Any] = {
        "method": "sendMessage",
        "chat_id": incoming.chat_id,
        "text": text,
        "parse_mode": "HTML",
    }
    if button and settings.TELEGRAM_WEBAPP_URL:
        label = texts.MESSAGES[incoming.language][button]
        reply["reply_markup"] = {
            "inline_keyboard": [[{"text": label, "web_app": {"url": settings.TELEGRAM_WEBAPP_URL}}]]
        }
    return reply


# -- one load as text ---------------------------------------------------------------------


def _load_text(load: Load, language: str, now: datetime) -> str:
    t = texts.MESSAGES[language]
    origin = getattr(load.origin, f"name_{language}")
    destination = getattr(load.destination, f"name_{language}")
    facts = [texts.CARGO[language].get(load.cargo_type, load.cargo_type)]
    if load.weight_tons is not None:
        facts.append(f"{_plain_number(load.weight_tons)} {t['tons']}")
    if load.truck_type:
        facts.append(texts.TRUCK[language].get(load.truck_type, load.truck_type))
    facts.append(_ago(load.posted_at, now, t))
    if price := _price(load, t):
        facts.append(price)
    head = f"<b>{escape(origin)} → {escape(destination)}</b>"
    return f"{head}\n{escape(' · '.join(facts))}"


def _plain_number(value: Decimal) -> str:
    """20.00 -> "20", 0.50 -> "0.5"."""
    return format(value.normalize(), "f")


def _price(load: Load, t: dict[str, str] | Any) -> str | None:
    if load.price_amount is not None:
        amount = load.price_amount
        digits = f"{int(amount):,}" if amount == amount.to_integral_value() else f"{amount:,.2f}"
        return f"{digits.replace(',', ' ')} {load.price_currency}"
    return t["negotiable"] if load.price_negotiable else None


def _ago(posted_at: datetime, now: datetime, t: Any) -> str:
    seconds = max(int((now - posted_at).total_seconds()), 0)
    if seconds < 60:
        return str(t["now"])
    if seconds < 3600:
        return str(t["minutes"]).format(n=seconds // 60)
    if seconds < 86400:
        return str(t["hours"]).format(n=seconds // 3600)
    return str(t["days"]).format(n=seconds // 86400)
