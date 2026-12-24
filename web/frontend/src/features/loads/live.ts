// Pure helpers that fold a live event into the data the page already holds. They return new
// objects and never change their argument, so React Query and React see the change.

import type { Load, LocationRef } from "../../lib/domain";
import type { LoadMapData } from "./queries";

function toPlace(place: LocationRef): LoadMapData["places"][number] {
  return {
    slug: place.slug,
    kind: place.kind,
    country_code: place.country_code,
    name_uz: place.name_uz,
    name_ru: place.name_ru,
    name_en: place.name_en,
    latitude: place.latitude,
    longitude: place.longitude,
  };
}

/** A load was created: its route gets one more load, or appears. */
export function addLoadToMap(map: LoadMapData, load: Load): LoadMapData {
  const origin = load.origin.slug;
  const destination = load.destination.slug;
  const known = new Set(map.places.map((place) => place.slug));
  const places = [...map.places];
  for (const place of [load.origin, load.destination]) {
    if (!known.has(place.slug)) {
      known.add(place.slug);
      places.push(toPlace(place));
    }
  }
  const exists = map.routes.some((r) => r.origin === origin && r.destination === destination);
  const routes = exists
    ? map.routes.map((r) =>
        r.origin === origin && r.destination === destination
          ? { ...r, count: r.count + 1, latest_posted_at: load.posted_at }
          : r,
      )
    : [...map.routes, { origin, destination, count: 1, latest_posted_at: load.posted_at }];
  return { ...map, places, routes, total_loads: map.total_loads + 1 };
}

/** Put newly arrived loads in front of the list, newest first, without repeating one. */
export function mergeHead(head: readonly Load[], pages: readonly Load[]): Load[] {
  const seen = new Set<string>();
  const merged: Load[] = [];
  for (const load of [...head, ...pages]) {
    if (seen.has(load.public_id)) continue;
    seen.add(load.public_id);
    merged.push(load);
  }
  return merged;
}

export function flattenPages(pages: readonly { results: readonly Load[] }[] | undefined): Load[] {
  return pages ? pages.flatMap((page) => page.results) : [];
}
