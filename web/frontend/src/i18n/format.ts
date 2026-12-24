// Display formatting for loads. Pure functions: the current time and the language are passed in,
// so a screenshot or a test always gets the same text. Missing values stay missing (null), they
// are never turned into 0 or a guess.

import { formatNumber, type Lang, type Translate } from "./translate";

const NBSP = "\u00a0";

/** Place names arrive with a plain apostrophe (Farg'ona); Uzbek spells oʻ and gʻ with U+02BB. */
export function letters(text: string): string {
  return text.replace(/([oOgG])'/g, "$1\u02bb");
}

export interface Named {
  name_uz: string;
  name_ru: string;
  name_en: string;
}

export function placeName(place: Named, lang: Lang): string {
  if (lang === "ru") return place.name_ru;
  if (lang === "en") return place.name_en;
  return letters(place.name_uz);
}

function decimal(value: number, lang: Lang): string {
  const text = String(Math.round(value * 10) / 10);
  return lang === "en" ? text : text.replace(".", ",");
}

/** "14.00" becomes "14 t", "4.40" becomes "4,4 t". */
export function formatWeight(tons: string | null, lang: Lang, t: Translate): string | null {
  if (tons === null) return null;
  return `${decimal(Number(tons), lang)}${NBSP}${t("unit.ton")}`;
}

export function formatVolume(m3: string | null, lang: Lang, t: Translate): string | null {
  if (m3 === null) return null;
  return `${decimal(Number(m3), lang)}${NBSP}${t("unit.m3")}`;
}

export function formatPrice(
  amount: string | null,
  currency: "UZS" | "USD" | null,
  lang: Lang,
  t: Translate,
): string | null {
  if (amount === null) return null;
  const grouped = formatNumber(Number(amount), lang);
  if (currency === "USD") return `${t("currency.USD")}${grouped}`;
  return `${grouped}${NBSP}${t("currency.UZS")}`;
}

const clock = new Intl.DateTimeFormat("en-GB", {
  hour: "2-digit",
  minute: "2-digit",
  hourCycle: "h23",
  timeZone: "Asia/Tashkent",
});

/** Times are stored in UTC and shown in Tashkent time. */
export function clockTime(iso: string): string {
  return clock.format(new Date(iso));
}

export function relativeTime(iso: string, now: Date, t: Translate): string {
  const seconds = Math.max(0, Math.round((now.getTime() - Date.parse(iso)) / 1000));
  if (seconds < 45) return t("load.ago.now");
  const minutes = Math.round(seconds / 60);
  if (minutes < 60) return t("load.ago.minutes", { count: minutes });
  const hours = Math.round(minutes / 60);
  if (hours < 24) return t("load.ago.hours", { count: hours });
  return t("load.ago.days", { count: Math.round(hours / 24) });
}

const tashkentDay = new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Tashkent" });

/** "bugun" / "ertaga" for the next two days, otherwise "25-dek". `date` is YYYY-MM-DD. */
export function pickupLabel(date: string | null, now: Date, t: Translate): string | null {
  if (date === null) return null;
  const today = tashkentDay.format(now);
  const diff = Math.round((Date.parse(date) - Date.parse(today)) / 86_400_000);
  if (diff === 0) return t("load.pickup.today");
  if (diff === 1) return t("load.pickup.tomorrow");
  return dateLabel(date, t);
}

export function dateLabel(date: string, t: Translate): string {
  const [, month, day] = date.split("-").map(Number);
  if (month === undefined || day === undefined) return date;
  return t("date.format", {
    day: String(day),
    month: t(`month.${String(month)}` as "month.1"),
  });
}

/** The short number printed in the corner of a waybill: first eight hex digits of the public id. */
export function loadSerial(publicId: string): string {
  const hex = publicId.replace(/-/g, "").toUpperCase();
  return `${hex.slice(0, 4)}-${hex.slice(4, 8)}`;
}
