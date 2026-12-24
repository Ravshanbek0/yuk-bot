import { describe, expect, it } from "vitest";

import type { Load } from "../../lib/domain";
import { reduceLive } from "./useLiveLoads";

function load(id: string): Load {
  const place = (slug: string) => ({
    slug,
    kind: "city",
    country_code: "UZ",
    name_uz: slug,
    name_ru: slug,
    name_en: slug,
    latitude: 41,
    longitude: 69,
    region: null,
  });
  return {
    public_id: id,
    origin: place("tashkent"),
    destination: place("fergana"),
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

const start = { scope: "a", head: [], pending: [], fresh: [], expired: [] };

describe("reduceLive", () => {
  it("puts a load at the top and marks it fresh when it may be inserted at once", () => {
    const next = reduceLive(start, {
      type: "created",
      scope: "a",
      load: load("1"),
      immediate: true,
    });
    expect(next.head.map((l) => l.public_id)).toEqual(["1"]);
    expect(next.fresh).toEqual(["1"]);
    expect(next.pending).toEqual([]);
  });

  it("holds a load back, newest first, while the reader is busy", () => {
    let state = reduceLive(start, {
      type: "created",
      scope: "a",
      load: load("1"),
      immediate: false,
    });
    state = reduceLive(state, { type: "created", scope: "a", load: load("2"), immediate: false });
    expect(state.pending.map((l) => l.public_id)).toEqual(["2", "1"]);
    expect(state.head).toEqual([]);
    expect(state.fresh).toEqual([]);
  });

  it("flushes what was held to the top, in the same order, all of it fresh", () => {
    let state = reduceLive(start, {
      type: "created",
      scope: "a",
      load: load("1"),
      immediate: true,
    });
    state = reduceLive(state, { type: "created", scope: "a", load: load("2"), immediate: false });
    state = reduceLive(state, { type: "created", scope: "a", load: load("3"), immediate: false });
    state = reduceLive(state, { type: "flush", scope: "a" });
    expect(state.head.map((l) => l.public_id)).toEqual(["3", "2", "1"]);
    expect(state.pending).toEqual([]);
    // "1" was fresh already; the two that were held join it, newest first like the list.
    expect(state.fresh).toEqual(["1", "3", "2"]);
  });

  it("ignores a load it already has, whether shown or held (the stream can repeat after a resume)", () => {
    let state = reduceLive(start, {
      type: "created",
      scope: "a",
      load: load("1"),
      immediate: true,
    });
    state = reduceLive(state, { type: "created", scope: "a", load: load("2"), immediate: false });
    const again = reduceLive(state, {
      type: "created",
      scope: "a",
      load: load("1"),
      immediate: false,
    });
    const twice = reduceLive(again, {
      type: "created",
      scope: "a",
      load: load("2"),
      immediate: true,
    });
    expect(twice).toBe(state);
  });

  it("removes an expired load from what is shown and what is held, and remembers it", () => {
    let state = reduceLive(start, {
      type: "created",
      scope: "a",
      load: load("1"),
      immediate: true,
    });
    state = reduceLive(state, { type: "created", scope: "a", load: load("2"), immediate: false });
    state = reduceLive(state, { type: "expired", scope: "a", ids: ["1", "2", "9"] });
    expect(state.head).toEqual([]);
    expect(state.pending).toEqual([]);
    // Remembered so a fetched page that still lists it does not bring it back.
    expect(state.expired).toEqual(["1", "2", "9"]);
  });

  it("stops marking a load fresh when its time is up", () => {
    let state = reduceLive(start, {
      type: "created",
      scope: "a",
      load: load("1"),
      immediate: true,
    });
    state = reduceLive(state, { type: "created", scope: "a", load: load("2"), immediate: true });
    state = reduceLive(state, { type: "stale", scope: "a", id: "1" });
    expect(state.fresh).toEqual(["2"]);
  });

  it("starts over when the list was asked for something else (other filters)", () => {
    const state = reduceLive(start, {
      type: "created",
      scope: "a",
      load: load("1"),
      immediate: true,
    });
    const other = reduceLive(state, {
      type: "created",
      scope: "b",
      load: load("2"),
      immediate: true,
    });
    expect(other.scope).toBe("b");
    expect(other.head.map((l) => l.public_id)).toEqual(["2"]);
    expect(other.expired).toEqual([]);
  });

  it("forgets everything on a resync", () => {
    let state = reduceLive(start, {
      type: "created",
      scope: "a",
      load: load("1"),
      immediate: true,
    });
    state = reduceLive(state, { type: "expired", scope: "a", ids: ["5"] });
    expect(reduceLive(state, { type: "reset", scope: "a" })).toEqual(start);
  });
});
