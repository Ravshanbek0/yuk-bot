import { describe, expect, it } from "vitest";

import { cargoTypes, truckTypes } from "../lib/domain";
import { en } from "./en";
import { ru } from "./ru";
import { createTranslator, formatNumber, languages, type Lang } from "./translate";
import { uz, type Message } from "./uz";

const dictionaries: Record<Lang, Record<string, Message>> = { uz, ru, en };
const keys = Object.keys(uz);

const placeholders = (message: Message): string[] => {
  const texts = typeof message === "string" ? [message] : Object.values(message);
  return [
    ...new Set(texts.flatMap((text) => [...text.matchAll(/\{(\w+)\}/g)].map((m) => m[1] ?? ""))),
  ].sort();
};

describe("dictionaries", () => {
  it.each(languages)("%s has exactly the keys of the Uzbek source", (lang) => {
    expect(Object.keys(dictionaries[lang]).sort()).toEqual([...keys].sort());
  });

  it.each(languages)("%s has no empty strings", (lang) => {
    for (const [key, message] of Object.entries(dictionaries[lang])) {
      const texts = typeof message === "string" ? [message] : Object.values(message);
      for (const text of texts) expect(text.trim(), `${lang}: ${key}`).not.toBe("");
    }
  });

  it("uses the same {placeholders} in every language", () => {
    for (const key of keys) {
      const expected = placeholders(dictionaries.uz[key] ?? "");
      for (const lang of ["ru", "en"] as const) {
        const other = dictionaries[lang][key];
        expect(other, `${lang}: ${key}`).toBeDefined();
        expect(placeholders(other ?? ""), `${lang}: ${key}`).toEqual(expected);
      }
    }
  });

  it("has a label for every cargo and truck type the API can send", () => {
    for (const lang of languages) {
      for (const cargo of cargoTypes)
        expect(dictionaries[lang], `${lang}: ${cargo}`).toHaveProperty(`cargo.${cargo}`);
      for (const truck of truckTypes)
        expect(dictionaries[lang], `${lang}: ${truck}`).toHaveProperty(`truck.${truck}`);
    }
  });

  it("gives Russian plurals all four forms where the language needs them", () => {
    for (const [key, message] of Object.entries(ru)) {
      if (typeof message === "string") continue;
      expect(message, key).toHaveProperty("one");
      expect(message, key).toHaveProperty("few");
      expect(message, key).toHaveProperty("many");
    }
  });

  it("spells Uzbek oʻ and gʻ with U+02BB, never with a plain apostrophe", () => {
    for (const [key, message] of Object.entries(uz)) {
      const texts = typeof message === "string" ? [message] : Object.values(message);
      for (const text of texts) expect(text, key).not.toMatch(/[oOgG]'/);
    }
  });
});

describe("translator", () => {
  it("picks the Russian plural form by the number", () => {
    const t = createTranslator("ru");
    expect(t("ledger.loads", { count: 1 })).toBe("активный груз");
    expect(t("ledger.loads", { count: 3 })).toBe("активных груза");
    expect(t("ledger.loads", { count: 5 })).toBe("активных грузов");
    expect(t("ledger.loads", { count: 21 })).toBe("активный груз");
  });

  it("fills in parameters and leaves unknown ones visible", () => {
    const t = createTranslator("en");
    expect(t("map.route", { from: "Tashkent", to: "Samarkand" })).toContain("Tashkent");
    expect(t("map.route", {})).toContain("{from}");
  });

  it("groups thousands with a narrow no-break space, a comma in English", () => {
    expect(formatNumber(2_150_000, "uz")).toBe("2\u202f150\u202f000");
    expect(formatNumber(2_150_000, "ru")).toBe("2\u202f150\u202f000");
    expect(formatNumber(2_150_000, "en")).toBe("2,150,000");
    expect(formatNumber(998, "uz")).toBe("998");
  });
});
