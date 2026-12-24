import { describe, expect, it } from "vitest";

import type { Load } from "../../lib/domain";
import { addLoadToMap, flattenPages, mergeHead } from "./live";
import type { LoadMapData } from "./queries";

function place(slug: string) {
  return {
    slug,
    kind: "city" as const,
    country_code: "UZ",
    name_uz: slug,
    name_ru: slug,
    name_en: slug,
    latitude: 41,
    longitude: 69,
  };
}

function load(id: string, from = "tashkent", to = "fergana"): Load {
  return {
    public_id: id,
    origin: { ...place(from), region: null },
    destination: { ...place(to), region: null },
    cargo_type: "cement",
    weight_tons: null,
    volume_m3: null,
    truck_type: null,
    price_amount: null,
    price_currency: null,
    price_negotiable: false,
    pickup_date: null,
    posted_at: "2026-12-24T09:00:00Z",
    expires_at: "2026-12-31T09:00:00Z",
    status: "active",
  } as unknown as Load;
}

const map: LoadMapData = {
  generated_at: "2026-12-24T08:00:00Z",
  total_loads: 3,
  places: [place("tashkent"), place("fergana")],
  routes: [
    {
      origin: "tashkent",
      destination: "fergana",
      count: 3,
      latest_posted_at: "2026-12-24T07:00:00Z",
    },
  ],
} as unknown as LoadMapData;

describe("addLoadToMap", () => {
  it("counts a load on a route that exists", () => {
    const next = addLoadToMap(map, load("a"));
    expect(next.total_loads).toBe(4);
    expect(next.routes).toHaveLength(1);
    expect(next.routes[0]?.count).toBe(4);
    expect(next.routes[0]?.latest_posted_at).toBe("2026-12-24T09:00:00Z");
  });

  it("adds a new route and the places it needs", () => {
    const next = addLoadToMap(map, load("a", "tashkent", "nukus"));
    expect(next.routes).toHaveLength(2);
    expect(next.places.map((p) => p.slug)).toEqual(["tashkent", "fergana", "nukus"]);
    expect(next.routes[1]).toMatchObject({ origin: "tashkent", destination: "nukus", count: 1 });
  });

  it("does not change the data it was given", () => {
    const before = JSON.stringify(map);
    addLoadToMap(map, load("a", "x", "y"));
    expect(JSON.stringify(map)).toBe(before);
  });

  it("keeps the opposite direction as its own route", () => {
    const next = addLoadToMap(map, load("a", "fergana", "tashkent"));
    expect(next.routes).toHaveLength(2);
    expect(next.routes[0]?.count).toBe(3);
  });
});

describe("mergeHead", () => {
  it("puts new loads first and never repeats one", () => {
    const merged = mergeHead([load("c"), load("b")], [load("b"), load("a")]);
    expect(merged.map((l) => l.public_id)).toEqual(["c", "b", "a"]);
  });
});

describe("flattenPages", () => {
  it("joins pages in order and copes with no data yet", () => {
    expect(flattenPages(undefined)).toEqual([]);
    const pages = [{ results: [load("a")] }, { results: [load("b"), load("c")] }];
    expect(flattenPages(pages).map((l) => l.public_id)).toEqual(["a", "b", "c"]);
  });
});
