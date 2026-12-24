import { en } from "./en";
import { ru } from "./ru";
import { uz, type Message, type MessageKey } from "./uz";

export const languages = ["uz", "ru", "en"] as const;
export type Lang = (typeof languages)[number];
export const defaultLang: Lang = "uz";

export type Params = Record<string, string | number>;
export type Translate = (key: MessageKey, params?: Params) => string;

const dictionaries: Record<Lang, Record<MessageKey, Message>> = { uz, ru, en };

export function isLang(value: unknown): value is Lang {
  return typeof value === "string" && (languages as readonly string[]).includes(value);
}

/** Thousands are separated by a narrow no-break space (Uzbek, Russian) or a comma (English). */
export function formatNumber(value: number, lang: Lang): string {
  const grouped = String(Math.round(value)).replace(
    /\B(?=(\d{3})+(?!\d))/g,
    lang === "en" ? "," : "\u202f",
  );
  return grouped;
}

export function createTranslator(lang: Lang): Translate {
  const dictionary = dictionaries[lang];
  const rules = new Intl.PluralRules(lang);
  return (key, params) => {
    const message = dictionary[key];
    let text: string;
    if (typeof message === "string") {
      text = message;
    } else {
      const count = typeof params?.count === "number" ? params.count : 1;
      text = message[rules.select(count) as keyof typeof message] ?? message.other;
    }
    if (!params) return text;
    return text.replace(/\{(\w+)\}/g, (whole, name: string) => {
      const value = params[name];
      if (value === undefined) return whole;
      return typeof value === "number" ? formatNumber(value, lang) : value;
    });
  };
}
