import { describe, expect, it } from "vitest";

import type { Load } from "../../lib/domain";
import {
  activeGroups,
  cleanDecimal,
  filtersToParams,
  hasFilters,
  matchesFilters,
  parseFilters,
  parseSelection,
  selectionToParams,
  toApiQuery,
  withoutGroup,
} from "./filters";

const params = (text: string) => new URLSearchParams(text);

function load(overrides: Partial<Load> = {}): Load {
  const place = (slug: string) =>
    ({
      slug,
      kind: "district_town",
      country_code: "UZ",
      name_uz: slug,
      name_ru: slug,
      name_en: slug,
      latitude: 41,
      longitude: 69,
    }) as unknown as Load["origin"];
  return {
    public_id: "6f1c2c1e-2b0a-4d2a-9a43-0d7c3a0c9a11",
    origin: place("tashkent"),
    destination: place("fergana"),
    cargo_type: "cement",
    weight_tons: "10.00",
    volume_m3: null,
    truck_type: "fura",
    price_amount: "5000000.00",
    price_currency: "UZS",
    price_negotiable: false,
    pickup_date: "2026-12-26",
    posted_at: "2026-12-24T08:00:00Z",
    expires_at: "2026-12-31T08:00:00Z",
    status: "active",
    ...overrides,
  };
}

describe("cleanDecimal", () => {
  it("accepts a comma and trims leading zeros", () => {
    expect(cleanDecimal("12,5", 5)).toBe("12.5");
    expect(cleanDecimal(" 007 ", 5)).toBe("7");
    expect(cleanDecimal("0.25", 5)).toBe("0.25");
  });

  it("rejects anything that is not a plain non-negative number", () => {
    for (const bad of ["", "abc", "-1", "1e3", "1.234", "1,2,3", "123456", null, undefined]) {
      expect(cleanDecimal(bad, 5)).toBeNull();
    }
  });
});

describe("parseFilters", () => {
  it("reads every valid filter", () => {
    const filters = parseFilters(
      params(
        "origin=tashkent&destination=fergana&truck_type=fura&cargo_type=cement&weight_min=5&weight_max=20" +
          "&pickup_from=2026-12-25&pickup_to=2026-12-31&currency=UZS&price_min=1000&price_max=9000",
      ),
    );
    expect(filters).toEqual({
      origin: "tashkent",
      destination: "fergana",
      truck_type: "fura",
      cargo_type: "cement",
      weight_min: "5",
      weight_max: "20",
      pickup_from: "2026-12-25",
      pickup_to: "2026-12-31",
      currency: "UZS",
      price_min: "1000",
      price_max: "9000",
    });
  });

  it("drops invalid values instead of passing them on to the API", () => {
    const filters = parseFilters(
      params(
        "origin=<script>&truck_type=spaceship&cargo_type=&weight_min=x&pickup_from=2026-02-31&currency=EUR",
      ),
    );
    expect(filters).toEqual({});
  });

  it("drops a range the API would refuse", () => {
    expect(parseFilters(params("weight_min=20&weight_max=5"))).toEqual({ weight_min: "20" });
    expect(parseFilters(params("pickup_from=2026-12-30&pickup_to=2026-12-25"))).toEqual({
      pickup_from: "2026-12-30",
    });
  });

  it("keeps a price only with its currency", () => {
    expect(parseFilters(params("price_min=100"))).toEqual({});
    expect(parseFilters(params("price_min=100&currency=USD"))).toEqual({
      currency: "USD",
      price_min: "100",
    });
  });

  it("round-trips through the query string", () => {
    const filters = parseFilters(params("origin=tashkent&weight_min=12,5&truck_type=fura"));
    expect(parseFilters(filtersToParams(filters))).toEqual(filters);
  });
});

describe("selection", () => {
  const id = "6f1c2c1e-2b0a-4d2a-9a43-0d7c3a0c9a11";

  it("reads a load id and a route", () => {
    expect(parseSelection(params(`load=${id}&route=tashkent~fergana`))).toEqual({
      load: id,
      route: { origin: "tashkent", destination: "fergana" },
    });
  });

  it("ignores anything that is not an id or two slugs", () => {
    expect(parseSelection(params("load=1; DROP TABLE&route=a~b~c"))).toEqual({});
    expect(parseSelection(params("route=only-one"))).toEqual({});
  });

  it("writes back what it read", () => {
    const selection = { load: id, route: { origin: "a", destination: "b" } };
    expect(parseSelection(selectionToParams(selection))).toEqual(selection);
  });
});

describe("groups and the API query", () => {
  it("counts weight, pickup and price as one chip each", () => {
    const filters = parseFilters(
      params("weight_min=5&weight_max=9&pickup_from=2026-12-25&currency=UZS&price_min=1"),
    );
    expect(activeGroups(filters)).toEqual(["weight", "pickup", "price"]);
    expect(hasFilters(filters)).toBe(true);
    expect(hasFilters({})).toBe(false);
  });

  it("removes a whole group", () => {
    const filters = parseFilters(params("weight_min=5&weight_max=9&origin=tashkent"));
    expect(withoutGroup(filters, "weight")).toEqual({ origin: "tashkent" });
  });

  it("lets a picked route replace the origin and destination", () => {
    expect(
      toApiQuery({ origin: "x", truck_type: "fura" }, { origin: "a", destination: "b" }),
    ).toEqual({ origin: "a", destination: "b", truck_type: "fura" });
    expect(toApiQuery({ origin: "x" })).toEqual({ origin: "x" });
  });
});

describe("matchesFilters (mirrors the server)", () => {
  it("matches everything when nothing is filtered", () => {
    expect(matchesFilters(load(), {})).toBe(true);
  });

  it("never matches a load that is not active", () => {
    expect(matchesFilters(load({ status: "expired" }), {})).toBe(false);
  });

  it("checks places, truck and cargo", () => {
    expect(matchesFilters(load(), { origin: "tashkent", destination: "fergana" })).toBe(true);
    expect(matchesFilters(load(), { origin: "samarkand" })).toBe(false);
    expect(matchesFilters(load(), { truck_type: "refrigerator" })).toBe(false);
    expect(matchesFilters(load(), { cargo_type: "cement" })).toBe(true);
  });

  it("uses the picked route over the filter places", () => {
    expect(
      matchesFilters(
        load(),
        { origin: "samarkand" },
        { origin: "tashkent", destination: "fergana" },
      ),
    ).toBe(true);
  });

  it("treats a missing value as a non-match when that value is filtered", () => {
    const unknown = load({ weight_tons: null, pickup_date: null, price_amount: null });
    expect(matchesFilters(unknown, {})).toBe(true);
    expect(matchesFilters(unknown, { weight_min: "1" })).toBe(false);
    expect(matchesFilters(unknown, { pickup_to: "2027-01-01" })).toBe(false);
    expect(matchesFilters(unknown, { currency: "UZS", price_max: "9" })).toBe(false);
    // The currency alone still matches a load priced in it, with or without an amount.
    expect(matchesFilters(unknown, { currency: "UZS" })).toBe(true);
    expect(
      matchesFilters(load({ price_currency: null, price_amount: null }), { currency: "UZS" }),
    ).toBe(false);
  });

  it("includes the bounds of weight, pickup and price ranges", () => {
    expect(matchesFilters(load(), { weight_min: "10", weight_max: "10" })).toBe(true);
    expect(matchesFilters(load(), { weight_min: "10.01" })).toBe(false);
    expect(matchesFilters(load(), { pickup_from: "2026-12-26", pickup_to: "2026-12-26" })).toBe(
      true,
    );
    expect(
      matchesFilters(load(), { currency: "UZS", price_min: "5000000", price_max: "5000000" }),
    ).toBe(true);
    expect(matchesFilters(load(), { currency: "USD" })).toBe(false);
  });
});
