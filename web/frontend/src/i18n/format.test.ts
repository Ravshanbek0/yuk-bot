import { describe, expect, it } from "vitest";

import {
  clockTime,
  dateLabel,
  formatPrice,
  formatVolume,
  formatWeight,
  letters,
  loadSerial,
  pickupLabel,
  placeName,
  relativeTime,
} from "./format";
import { createTranslator } from "./translate";

const uz = createTranslator("uz");
const en = createTranslator("en");
const NOW = new Date("2026-12-24T10:51:56Z");

describe("letters and place names", () => {
  it("turns the plain apostrophe of the data into the Uzbek letters", () => {
    expect(letters("Farg'ona")).toBe("Farg\u02bbona");
    expect(letters("Qo'qon, G'ijduvon, O'zbekiston")).toBe(
      "Qo\u02bbqon, G\u02bbijduvon, O\u02bbzbekiston",
    );
    expect(letters("Samarqand")).toBe("Samarqand");
  });

  it("picks the name by language and only converts the Uzbek one", () => {
    const place = { name_uz: "Farg'ona", name_ru: "Фергана", name_en: "Fergana" };
    expect(placeName(place, "uz")).toBe("Farg\u02bbona");
    expect(placeName(place, "ru")).toBe("Фергана");
    expect(placeName(place, "en")).toBe("Fergana");
  });
});

describe("numbers with units", () => {
  it("keeps missing values missing, never zero", () => {
    expect(formatWeight(null, "uz", uz)).toBeNull();
    expect(formatVolume(null, "uz", uz)).toBeNull();
    expect(formatPrice(null, "UZS", "uz", uz)).toBeNull();
    expect(formatPrice(null, null, "uz", uz)).toBeNull();
  });

  it("writes weight with one decimal and the unit, a comma in Uzbek and Russian", () => {
    expect(formatWeight("14.00", "uz", uz)).toBe("14\u00a0t");
    expect(formatWeight("4.40", "uz", uz)).toBe("4,4\u00a0t");
    expect(formatWeight("4.40", "en", en)).toBe("4.4\u00a0t");
    expect(formatVolume("31.80", "uz", uz)).toBe("31,8\u00a0m³");
  });

  it("writes sums with grouped digits and the currency in its own place", () => {
    expect(formatPrice("2150000.00", "UZS", "uz", uz)).toBe("2\u202f150\u202f000\u00a0soʻm");
    expect(formatPrice("1850.00", "USD", "en", en)).toBe("$1,850");
  });
});

describe("times", () => {
  it("shows Tashkent time for a UTC instant", () => {
    expect(clockTime("2026-12-24T10:51:56Z")).toBe("15:51");
    expect(clockTime("2026-12-24T19:30:00Z")).toBe("00:30");
  });

  it("says how long ago, in the right unit", () => {
    expect(relativeTime("2026-12-24T10:51:30Z", NOW, uz)).toBe("hozir");
    expect(relativeTime("2026-12-24T10:21:56Z", NOW, uz)).toBe("30 daq oldin");
    expect(relativeTime("2026-12-24T07:51:56Z", NOW, uz)).toBe("3 soat oldin");
    expect(relativeTime("2026-12-22T10:51:56Z", NOW, uz)).toBe("2 kun oldin");
  });

  it("says today and tomorrow, otherwise the date", () => {
    expect(pickupLabel(null, NOW, uz)).toBeNull();
    expect(pickupLabel("2026-12-24", NOW, uz)).toBe("bugun");
    expect(pickupLabel("2026-12-25", NOW, uz)).toBe("ertaga");
    expect(pickupLabel("2026-12-30", NOW, uz)).toBe("30-dek");
    expect(dateLabel("2027-01-03", en)).toBe("Jan 3");
  });
});

describe("loadSerial", () => {
  it("prints the first eight hex digits of the public id in two groups", () => {
    expect(loadSerial("ba0c97ee-53f7-59f8-8444-5f24fce6f9d3")).toBe("BA0C-97EE");
  });
});
