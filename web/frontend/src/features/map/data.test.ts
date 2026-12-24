import { describe, expect, it } from "vitest";

import type { MapPlace, MapRoute } from "../../lib/domain";
import { endsGeoJson, placesGeoJson, routeId, routesGeoJson } from "./data";

const place = (
  slug: string,
  lon: number,
  lat: number,
  kind: MapPlace["kind"] = "region_centre",
): MapPlace => ({
  slug,
  kind,
  country_code: "UZ",
  name_uz: `${slug}-uz`,
  name_ru: `${slug}-ru`,
  name_en: `${slug}-en`,
  latitude: lat,
  longitude: lon,
});

const tashkent = place("tashkent", 69.24, 41.3);
const places = [tashkent, place("samarkand", 66.96, 39.65), place("fergana", 71.79, 40.38)];

const route = (origin: string, destination: string, count: number): MapRoute => ({
  origin,
  destination,
  count,
  latest_posted_at: "2026-12-24T10:00:00Z",
});

describe("routesGeoJson", () => {
  const routes = [
    route("tashkent", "samarkand", 29),
    route("fergana", "tashkent", 7),
    route("tashkent", "fergana", 1),
  ];
  const collection = routesGeoJson(routes, places);

  it("draws the quiet routes first so busy corridors end up on top", () => {
    expect(collection.features.map((f) => f.properties.count)).toEqual([1, 7, 29]);
  });

  it("scales width by the square root of the count, 1 for the busiest", () => {
    const byCount = Object.fromEntries(
      collection.features.map((f) => [f.properties.count, f.properties.weight]),
    );
    expect(byCount[29]).toBe(1);
    expect(byCount[7]).toBeCloseTo(Math.sqrt(7 / 29), 9);
  });

  it("gives every route a stable id of origin and destination", () => {
    expect(collection.features.map((f) => f.properties.id)).toContain(
      routeId("tashkent", "samarkand"),
    );
    expect(routeId("a", "b")).not.toBe(routeId("b", "a"));
  });

  it("skips a route whose place is not in the list instead of crashing", () => {
    const partial = routesGeoJson(
      [route("tashkent", "nowhere", 5), route("tashkent", "fergana", 2)],
      places,
    );
    expect(partial.features).toHaveLength(1);
  });

  it("handles no routes", () => {
    expect(routesGeoJson([], places).features).toEqual([]);
  });
});

describe("placesGeoJson", () => {
  it("names a place in the language asked for, and converts the Uzbek apostrophe", () => {
    const named = [{ ...tashkent, name_uz: "Farg'ona" }];
    expect(placesGeoJson(named, "uz").features[0]?.properties.name).toBe("Farg\u02bbona");
    expect(placesGeoJson(named, "ru").features[0]?.properties.name).toBe("tashkent-ru");
    expect(placesGeoJson(named, "en").features[0]?.properties.name).toBe("tashkent-en");
  });

  it("writes longitude first, as GeoJSON requires", () => {
    expect(placesGeoJson(places, "en").features[0]?.geometry.coordinates).toEqual([69.24, 41.3]);
  });
});

describe("endsGeoJson", () => {
  it("is empty without a selected route", () => {
    expect(endsGeoJson(null, places, "en").features).toEqual([]);
  });

  it("marks the origin and the destination", () => {
    const ends = endsGeoJson({ origin: "tashkent", destination: "samarkand" }, places, "en");
    expect(ends.features.map((f) => f.properties.role)).toEqual(["origin", "destination"]);
    expect(ends.features.map((f) => f.properties.name)).toEqual(["tashkent-en", "samarkand-en"]);
    expect(ends.features[1]?.geometry.coordinates).toEqual([66.96, 39.65]);
  });
});
