"""Messy dispatcher messages for the demo, in three writing styles.

A message is rendered from the facts of a load, so the text and the structured record
always agree. Phone numbers and names in it are obviously fake: the phone uses operator
code "00", which should not be a live mobile code (not checked against the regulator's
numbering plan), and the names say "sample", "test" or "demo" in their own language. The
privacy tests rely on both facts.
"""

import random
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Final

FAKE_OPERATOR_CODE: Final = "00"

FAKE_NAMES: Final = {
    "uz_latn": ("Namuna Aka", "Test Usta", "Demo Haydovchi", "Sinov Dispetcher"),
    "uz_cyrl": ("Намуна Ака", "Тест Уста", "Демо Ҳайдовчи", "Синов Диспетчер"),
    "ru": ("Тест Диспетчер", "Демо Водитель", "Образец Петрович", "Пример Иванов"),
}
FAKE_HANDLE_PREFIX: Final = "@namuna_yuk_"


@dataclass(frozen=True)
class Labels:
    cargo: tuple[str, ...]
    weight: tuple[str, ...]
    truck: tuple[str, ...]
    price: tuple[str, ...]
    pickup: tuple[str, ...]
    phone: tuple[str, ...]
    som: str
    negotiable: tuple[str, ...]
    haggle: str
    days: tuple[str, ...]


_LABELS = {
    "uz_latn": Labels(
        cargo=("Yuk: {}", "{} bor", "{}"),
        weight=("{} tonna", "{} t", "Og'irligi: {} t"),
        truck=("{} kerak", "Mashina: {}", "{}"),
        price=("Narxi: {}", "Narx {}", "{}"),
        pickup=("Yuklash: {}", "{}"),
        phone=("Tel: {}", "☎️ {}", "{}"),
        som="so'm",
        negotiable=("kelishiladi", "kelishilgan holda"),
        haggle="kelishsa bo'ladi",
        days=("bugun", "ertaga", "indin"),
    ),
    "uz_cyrl": Labels(
        cargo=("Юк: {}", "{} бор", "{}"),
        weight=("{} тонна", "{} т", "Оғирлиги: {} т"),
        truck=("{} керак", "Машина: {}", "{}"),
        price=("Нархи: {}", "Нарх {}", "{}"),
        pickup=("Юклаш: {}", "{}"),
        phone=("Тел: {}", "☎️ {}", "{}"),
        som="сўм",
        negotiable=("келишилади", "келишилган ҳолда"),
        haggle="келишса бўлади",
        days=("бугун", "эртага", "индин"),
    ),
    "ru": Labels(
        cargo=("Груз: {}", "{}", "Есть {}"),
        weight=("{} тонн", "{} т", "Вес: {} т"),
        truck=("Нужна {}", "Машина: {}", "{}"),
        price=("Цена: {}", "Оплата {}", "{}"),
        pickup=("Погрузка: {}", "{}"),
        phone=("Тел: {}", "☎️ {}", "{}"),
        som="сум",
        negotiable=("договорная", "по договорённости"),
        haggle="торг",
        days=("сегодня", "завтра", "послезавтра"),
    ),
}
_EMOJI = ("🚛", "📍", "📦", "‼️", "✅")


@dataclass(frozen=True)
class MessageFacts:
    origin: str
    destination: str
    cargo: str | None
    weight_tons: Decimal | None
    truck: str | None
    price_amount: Decimal | None
    price_currency: str | None
    price_negotiable: bool
    pickup_offset_days: int | None  # days from the posting date, None if not stated
    pickup_date: date | None


def fake_phone(rng: random.Random) -> str:
    """A phone number that cannot exist: `+998 00 xxx xx xx` in one of several layouts."""
    d = "".join(rng.choice("0123456789") for _ in range(7))
    layouts = (
        f"+998 {FAKE_OPERATOR_CODE} {d[:3]} {d[3:5]} {d[5:]}",
        f"+998{FAKE_OPERATOR_CODE}{d}",
        f"998 {FAKE_OPERATOR_CODE} {d[:3]}-{d[3:5]}-{d[5:]}",
        f"({FAKE_OPERATOR_CODE}) {d[:3]} {d[3:5]} {d[5:]}",
        f"{FAKE_OPERATOR_CODE} {d[:3]}-{d[3:5]}-{d[5:]}",
        f"{FAKE_OPERATOR_CODE}{d}",
        f"+998-{FAKE_OPERATOR_CODE}-{d[:3]}-{d[3:5]}-{d[5:]}",
    )
    return rng.choice(layouts)


def fake_name(rng: random.Random, style: str) -> str:
    return rng.choice(FAKE_NAMES[style])


def _number(value: Decimal, rng: random.Random) -> str:
    text = f"{value.normalize():f}"
    return text.replace(".", rng.choice((".", ",")))


def _price_text(facts: MessageFacts, style: str, rng: random.Random) -> str | None:
    labels = _LABELS[style]
    if facts.price_amount is None:
        return rng.choice(labels.negotiable) if facts.price_negotiable else None
    amount = int(facts.price_amount)
    if facts.price_currency == "USD":
        text = rng.choice((f"{amount} $", f"{amount}$", f"{amount} USD", f"${amount}"))
    elif amount >= 1_000_000 and amount % 100_000 == 0 and rng.random() < 0.4:
        text = f"{amount / 1_000_000:g} mln".replace(".", ",")
        if style != "uz_latn":
            text = text.replace("mln", "млн")
    else:
        text = f"{amount:,}".replace(",", " ") + " " + labels.som
    if facts.price_negotiable:
        text += f", {labels.haggle}"
    return text


def _pickup_text(facts: MessageFacts, style: str) -> str | None:
    if facts.pickup_offset_days is None or facts.pickup_date is None:
        return None
    if 0 <= facts.pickup_offset_days < len(_LABELS[style].days):
        return _LABELS[style].days[facts.pickup_offset_days]
    return facts.pickup_date.strftime("%d.%m")


def _uzbek_suffix(place: str, kind: str) -> str:
    """Ablative "-dan" and dative "-ga/-ka/-qa" for a Latin Uzbek place name."""
    if kind == "from":
        return place + "dan"
    last = place[-1].lower()
    return place + {"k": "ka", "q": "qa"}.get(last, "ga")


def _route(facts: MessageFacts, style: str, rng: random.Random) -> str:
    a, b = facts.origin, facts.destination
    if style == "uz_latn":
        options = (
            f"{_uzbek_suffix(a, 'from')} {_uzbek_suffix(b, 'to')}",
            f"{a} - {b}",
            f"📍 {a} ➡️ {b}",
            f"{a} → {b}",
        )
    elif style == "ru":
        options = (f"{a} - {b}", f"{a} → {b}", f"из {a} в {b}", f"📍 {a} ➡️ {b}")
    else:
        options = (f"{a} - {b}", f"{a} → {b}", f"Йўналиш: {a} → {b}", f"📍 {a} ➡️ {b}")
    return rng.choice(options)


def render_message(
    facts: MessageFacts, style: str, phone: str, name: str, rng: random.Random
) -> str:
    labels = _LABELS[style]
    lines = [_route(facts, style, rng)]
    if facts.cargo:
        lines.append(rng.choice(labels.cargo).format(facts.cargo))
    if facts.weight_tons is not None:
        lines.append(rng.choice(labels.weight).format(_number(facts.weight_tons, rng)))
    if facts.truck:
        lines.append(rng.choice(labels.truck).format(facts.truck))
    if (price := _price_text(facts, style, rng)) is not None:
        lines.append(rng.choice(labels.price).format(price))
    if (pickup := _pickup_text(facts, style)) is not None:
        lines.append(rng.choice(labels.pickup).format(pickup))
    contact = rng.choice(labels.phone).format(phone) + " " + name
    if rng.random() < 0.3:
        contact += f" {FAKE_HANDLE_PREFIX}{rng.randrange(100):02d}"
    lines.append(contact)

    # Short messages in groups are often one line; some are shouted; some start with emoji.
    text = rng.choice(("\n", "\n", " | ", ", ")).join(lines)
    if rng.random() < 0.12:
        text = text.upper()
    if rng.random() < 0.3:
        text = f"{rng.choice(_EMOJI)} {text}"
    return text
