// Small, fixed data for the page tests: the same shapes the API sends, with a few loads, two
// routes and the counters. Nothing here is random, so a failing test fails the same way twice.

import type { Load, LocationRef } from "../lib/domain";
import type { LoadMapData, LocationSuggestion, Overview } from "../features/loads/queries";

export const place = (slug: string, uz: string, ru: string, en: string): LocationRef => ({
  slug,
  kind: "region_centre",
  country_code: "UZ",
  name_uz: uz,
  name_ru: ru,
  name_en: en,
  latitude: 41,
  longitude: 69,
});

export const tashkent = place("tashkent", "Toshkent", "Ташкент", "Tashkent");
export const samarkand = place("samarkand", "Samarqand", "Самарканд", "Samarkand");
export const fergana = place("fergana", "Fargʻona", "Фергана", "Fergana");

export function makeLoad(id: string, origin: LocationRef, destination: LocationRef): Load {
  return {
    public_id: id,
    origin,
    destination,
    cargo_type: "cement",
    weight_tons: "19.40",
    volume_m3: "31.80",
    truck_type: "fura",
    price_amount: "2150000.00",
    price_currency: "UZS",
    price_negotiable: false,
    pickup_date: "2026-12-25",
    posted_at: "2026-12-24T10:40:00Z",
    expires_at: "2026-12-25T10:00:00Z",
    status: "active",
  };
}

export const LOAD_A = makeLoad("11111111-1111-4111-8111-111111111111", tashkent, samarkand);
export const LOAD_B = makeLoad("22222222-2222-4222-8222-222222222222", samarkand, tashkent);
export const LOAD_C = makeLoad("33333333-3333-4333-8333-333333333333", tashkent, fergana);

export const MAP: LoadMapData = {
  generated_at: "2026-12-24T10:50:00Z",
  total_loads: 3,
  places: [tashkent, samarkand, fergana],
  routes: [
    {
      origin: "tashkent",
      destination: "samarkand",
      count: 1,
      latest_posted_at: "2026-12-24T10:40:00Z",
    },
    {
      origin: "samarkand",
      destination: "tashkent",
      count: 1,
      latest_posted_at: "2026-12-24T10:40:00Z",
    },
    {
      origin: "tashkent",
      destination: "fergana",
      count: 1,
      latest_posted_at: "2026-12-24T10:40:00Z",
    },
  ],
};

export const OVERVIEW = {
  active_loads: 3,
  active_routes: 3,
  posted_last_24h: 3,
} as Overview;

export const SUGGESTIONS = [
  { ...samarkand, region: "Samarqand viloyati", matched_alias: null },
] as unknown as LocationSuggestion[];
