// Turns API shapes into the GeoJSON the map style draws. Pure functions, so they are tested
// without a map.

import type { Feature, FeatureCollection, LineString, Point } from "geojson";

import { letters } from "../../i18n/format";
import type { Lang } from "../../i18n/translate";
import type { MapPlace, MapRoute } from "../../lib/domain";
import { arcCoordinates } from "./arcs";

export const routeId = (origin: string, destination: string) => `${origin}>${destination}`;

export interface RouteProps {
  id: string;
  origin: string;
  destination: string;
  count: number;
  /** sqrt(count / busiest): 1 for the busiest route. Width and opacity both follow it. */
  weight: number;
}

export function routesGeoJson(
  routes: readonly MapRoute[],
  places: readonly MapPlace[],
): FeatureCollection<LineString, RouteProps> {
  const bySlug = new Map(places.map((place) => [place.slug, place]));
  const busiest = Math.max(1, ...routes.map((route) => route.count));
  const features: Feature<LineString, RouteProps>[] = [];
  for (const route of routes) {
    const from = bySlug.get(route.origin);
    const to = bySlug.get(route.destination);
    if (!from || !to) continue;
    features.push({
      type: "Feature",
      properties: {
        id: routeId(route.origin, route.destination),
        origin: route.origin,
        destination: route.destination,
        count: route.count,
        weight: Math.sqrt(route.count / busiest),
      },
      geometry: {
        type: "LineString",
        coordinates: arcCoordinates([from.longitude, from.latitude], [to.longitude, to.latitude]),
      },
    });
  }
  // Light lines first, so the busy corridors are drawn on top of the quiet ones.
  features.sort((a, b) => a.properties.count - b.properties.count);
  return { type: "FeatureCollection", features };
}

export interface PlaceProps {
  slug: string;
  name: string;
  kind: MapPlace["kind"];
}

const labelOf = (place: MapPlace, lang: Lang) =>
  lang === "ru" ? place.name_ru : lang === "en" ? place.name_en : letters(place.name_uz);

export function placesGeoJson(
  places: readonly MapPlace[],
  lang: Lang,
): FeatureCollection<Point, PlaceProps> {
  return {
    type: "FeatureCollection",
    features: places.map((place) => ({
      type: "Feature",
      properties: { slug: place.slug, name: labelOf(place, lang), kind: place.kind },
      geometry: { type: "Point", coordinates: [place.longitude, place.latitude] },
    })),
  };
}

export interface EndProps {
  role: "origin" | "destination";
  routeId: string;
  /** The place's name in the page language: the map labels the two ends of the open route. */
  name: string;
}

/** The two dots of one route: hollow where the cargo starts, solid where it ends. */
export function endsGeoJson(
  route: Pick<MapRoute, "origin" | "destination"> | null,
  places: readonly MapPlace[],
  lang: Lang,
): FeatureCollection<Point, EndProps> {
  if (!route) return { type: "FeatureCollection", features: [] };
  const bySlug = new Map(places.map((place) => [place.slug, place]));
  const id = routeId(route.origin, route.destination);
  const features: Feature<Point, EndProps>[] = [];
  for (const [role, slug] of [
    ["origin", route.origin],
    ["destination", route.destination],
  ] as const) {
    const place = bySlug.get(slug);
    if (place) {
      features.push({
        type: "Feature",
        properties: { role, routeId: id, name: labelOf(place, lang) },
        geometry: { type: "Point", coordinates: [place.longitude, place.latitude] },
      });
    }
  }
  return { type: "FeatureCollection", features };
}
