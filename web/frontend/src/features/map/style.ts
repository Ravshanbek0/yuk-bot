// The map's look, once per theme. A style is plain data: no network, no map instance, so it is
// tested without a browser. Every colour comes from the design tokens (map* and the ink, surface
// and accent colours); nothing here is a default tile style with a new colour.
//
// What is drawn, bottom to top:
//   land and sea from a bundled outline of Central Asia (always available, even offline),
//   water, rivers, regional borders and only the main roads from vector tiles (OpenMapTiles
//   schema; optional: without `tilesUrl` the map still shows land, borders, routes and places),
//   the route arcs (a faint texture: the map is for seeing where one load goes, not for reading
//   the whole network), the focused route, and the place dots and names, which come from our own
//   data and are set in the same typeface as the page.

import type {
  DataDrivenPropertyValueSpecification,
  ExpressionSpecification,
  LayerSpecification,
  StyleSpecification,
} from "maplibre-gl";

import { palettes, type ThemeName } from "../../design/tokens";
import type { Lang } from "../../i18n/translate";

export const SOURCES = {
  countries: "countries",
  tiles: "tiles",
  routes: "routes",
  places: "places",
  ends: "ends",
  fresh: "fresh",
} as const;

export const LAYERS = {
  routes: "routes",
  routesHover: "routes-hover",
  routesSelectedCasing: "routes-selected-casing",
  routesSelected: "routes-selected",
  routesFresh: "routes-fresh",
  ends: "route-ends",
  endLabels: "route-end-labels",
  placeDots: "place-dots",
  placeLabels: "place-labels",
} as const;

export const FONTS = {
  medium: ["Onest Medium"],
  semibold: ["Onest SemiBold"],
  bold: ["Onest Bold"],
} as const;

/** From this zoom on the map also names district towns and places across the border. */
export const MINOR_PLACES_ZOOM = 6;

/** The zoom range the product uses: the whole country down to a city. */
export const MAP_LIMITS = {
  minZoom: 3.2,
  maxZoom: 9,
  /**
   * [west, south], [east, north]. On a phone the map is a tall full-screen canvas and the bottom
   * sheet hides its lower part, so the camera has to sit well south of the country to keep the
   * country in the free part above the sheet; the bounds also limit how far out the map may go.
   * The bundled outline covers the whole world, so nothing outside them is bare.
   */
  maxBounds: [
    [40, 14],
    [92, 58],
  ] as [[number, number], [number, number]],
  /** Uzbekistan and its neighbours' border towns, the view the page opens on. */
  home: [
    [55.6, 37],
    [75.4, 45.9],
  ] as [[number, number], [number, number]],
};

export interface StyleOptions {
  theme: ThemeName;
  lang: Lang;
  /** TileJSON of an OpenMapTiles-schema vector tile set. Leave out for a tile-less map. */
  tilesUrl?: string | undefined;
  glyphsUrl?: string;
  countriesUrl?: string;
}

export const DEFAULT_GLYPHS_URL = "/map/fonts/{fontstack}/{range}.pbf";
export const DEFAULT_COUNTRIES_URL = "/map/countries.json";
/** Free, keyless, OpenMapTiles schema. The production deployment can host its own (docs/DECISIONS.md). */
export const OPENFREEMAP_URL = "https://tiles.openfreemap.org/planet";

/**
 * Filters of the place layers. `hidden` are places the open route already names with its own
 * markers, so they are not drawn twice. Regional centres are always shown, everything else only
 * when zoomed in (the minor layers carry the zoom limit).
 */
export function placeFilters(hidden: readonly string[]): {
  centres: ExpressionSpecification;
  minor: ExpressionSpecification;
} {
  const isCentre: ExpressionSpecification = ["==", ["get", "kind"], "region_centre"];
  const shown: ExpressionSpecification = ["!", ["in", ["get", "slug"], ["literal", [...hidden]]]];
  return { centres: ["all", isCentre, shown], minor: ["all", ["!", isCentre], shown] };
}

export function withAlpha(hex: string, alpha: number): string {
  const n = parseInt(hex.slice(1), 16);
  return `rgba(${String((n >> 16) & 255)}, ${String((n >> 8) & 255)}, ${String(n & 255)}, ${String(alpha)})`;
}

const NONE_ID = "";
const idIs = (id: string): ExpressionSpecification => ["==", ["get", "id"], id];

/** name:uz, name:ru or name:en from the tiles, falling back to the Latin name, then to any name. */
function tileName(lang: Lang): ExpressionSpecification {
  return ["coalesce", ["get", `name:${lang}`], ["get", "name:latin"], ["get", "name"]];
}

/** Busy routes show a little more than quiet ones; with a route in focus all of them step back. */
export function routeOpacity(focused: boolean): DataDrivenPropertyValueSpecification<number> {
  return focused ? 0.05 : ["+", 0.05, ["*", ["get", "weight"], 0.2]];
}

export function buildMapStyle({
  theme,
  lang,
  tilesUrl,
  glyphsUrl,
  countriesUrl,
}: StyleOptions): StyleSpecification {
  const c = palettes[theme];
  const hasTiles = Boolean(tilesUrl);

  const width = (min: number, span: number): ExpressionSpecification => [
    "+",
    min,
    ["*", ["get", "weight"], span],
  ];

  const base: LayerSpecification[] = [
    { id: "sea", type: "background", paint: { "background-color": c.mapSea } },
    {
      id: "land-other",
      type: "fill",
      source: SOURCES.countries,
      filter: ["!", ["get", "uz"]],
      paint: { "fill-color": c.mapLandOther },
    },
    {
      id: "land",
      type: "fill",
      source: SOURCES.countries,
      filter: ["get", "uz"],
      paint: { "fill-color": c.mapLand },
    },
  ];

  const detail: LayerSpecification[] = hasTiles
    ? [
        {
          id: "water",
          type: "fill",
          source: SOURCES.tiles,
          "source-layer": "water",
          paint: { "fill-color": c.mapSea },
        },
        {
          id: "rivers",
          type: "line",
          source: SOURCES.tiles,
          "source-layer": "waterway",
          minzoom: 5,
          filter: ["==", ["get", "class"], "river"],
          paint: {
            "line-color": c.mapRiver,
            "line-width": ["interpolate", ["linear"], ["zoom"], 5, 0.6, 9, 1.8],
          },
        },
        {
          id: "region-borders",
          type: "line",
          source: SOURCES.tiles,
          "source-layer": "boundary",
          minzoom: 5,
          filter: ["all", ["==", ["get", "admin_level"], 4], ["!=", ["get", "maritime"], 1]],
          paint: {
            "line-color": c.mapRegion,
            "line-width": 0.9,
            "line-dasharray": [3, 2],
          },
        },
        {
          id: "roads-casing",
          type: "line",
          source: SOURCES.tiles,
          "source-layer": "transportation",
          minzoom: 7,
          filter: ["match", ["get", "class"], ["motorway", "trunk", "primary"], true, false],
          layout: { "line-cap": "round", "line-join": "round" },
          paint: {
            "line-color": c.mapRoadCasing,
            "line-width": ["interpolate", ["linear"], ["zoom"], 7, 2.4, 9, 4],
          },
        },
        {
          id: "roads-main",
          type: "line",
          source: SOURCES.tiles,
          "source-layer": "transportation",
          minzoom: 5,
          filter: [
            "step",
            ["zoom"],
            ["match", ["get", "class"], ["motorway", "trunk"], true, false],
            7,
            ["match", ["get", "class"], ["motorway", "trunk", "primary"], true, false],
          ],
          layout: { "line-cap": "round", "line-join": "round" },
          paint: {
            "line-color": c.mapRoad,
            "line-width": ["interpolate", ["linear"], ["zoom"], 5, 0.6, 7, 1.1, 9, 2],
          },
        },
      ]
    : [];

  const borders: LayerSpecification[] = [
    {
      id: "country-borders",
      type: "line",
      source: SOURCES.countries,
      paint: {
        "line-color": c.mapBorder,
        "line-width": ["interpolate", ["linear"], ["zoom"], 3, 0.7, 9, 1.5],
      },
    },
  ];

  const countryLabels: LayerSpecification[] = hasTiles
    ? [
        {
          id: "country-labels",
          type: "symbol",
          source: SOURCES.tiles,
          "source-layer": "place",
          minzoom: 3,
          maxzoom: 6.5,
          filter: ["==", ["get", "class"], "country"],
          layout: {
            "text-field": tileName(lang),
            "text-font": [...FONTS.semibold],
            "text-size": ["interpolate", ["linear"], ["zoom"], 3, 9.5, 6, 12],
            "text-transform": "uppercase",
            "text-letter-spacing": 0.14,
            "text-max-width": 8,
          },
          paint: { "text-color": c.ink3, "text-opacity": 0.85 },
        },
      ]
    : [];

  const routes: LayerSpecification[] = [
    {
      id: LAYERS.routes,
      type: "line",
      source: SOURCES.routes,
      layout: { "line-cap": "round", "line-join": "round" },
      paint: {
        // Faint where the cargo leaves, solid where it arrives: the direction reads without arrowheads.
        "line-gradient": [
          "interpolate",
          ["linear"],
          ["line-progress"],
          0,
          withAlpha(c.ink2, 0.35),
          1,
          withAlpha(c.ink2, 1),
        ],
        "line-opacity": routeOpacity(false),
        "line-width": [
          "interpolate",
          ["linear"],
          ["zoom"],
          3,
          width(0.4, 1),
          6,
          width(0.6, 2),
          9,
          width(1, 4),
        ],
      },
    },
    {
      id: LAYERS.routesHover,
      type: "line",
      source: SOURCES.routes,
      filter: idIs(NONE_ID),
      layout: { "line-cap": "round", "line-join": "round" },
      paint: {
        "line-gradient": [
          "interpolate",
          ["linear"],
          ["line-progress"],
          0,
          withAlpha(c.ink, 0.45),
          1,
          withAlpha(c.ink, 1),
        ],
        "line-width": [
          "interpolate",
          ["linear"],
          ["zoom"],
          3,
          width(1.2, 2.2),
          6,
          width(1.5, 4.2),
          9,
          width(2, 8),
        ],
      },
    },
    {
      id: LAYERS.routesSelectedCasing,
      type: "line",
      source: SOURCES.routes,
      filter: idIs(NONE_ID),
      layout: { "line-cap": "round", "line-join": "round" },
      paint: {
        "line-color": c.surface,
        "line-opacity": 0.92,
        "line-width": [
          "interpolate",
          ["linear"],
          ["zoom"],
          3,
          width(4, 2.2),
          6,
          width(4.6, 4.2),
          9,
          width(5.6, 8),
        ],
      },
    },
    {
      id: LAYERS.routesSelected,
      type: "line",
      source: SOURCES.routes,
      filter: idIs(NONE_ID),
      layout: { "line-cap": "round", "line-join": "round" },
      paint: {
        "line-gradient": [
          "interpolate",
          ["linear"],
          ["line-progress"],
          0,
          withAlpha(c.accent, 0.5),
          1,
          withAlpha(c.accent, 1),
        ],
        "line-width": [
          "interpolate",
          ["linear"],
          ["zoom"],
          3,
          width(2.2, 2.2),
          6,
          width(2.6, 4.2),
          9,
          width(3.4, 8),
        ],
      },
    },
    {
      // A load that has just arrived draws its route once: the page feeds this source a line that
      // grows from origin to destination, then fades. It is empty the rest of the time.
      id: LAYERS.routesFresh,
      type: "line",
      source: SOURCES.fresh,
      layout: { "line-cap": "round", "line-join": "round" },
      paint: {
        "line-color": c.accent,
        "line-opacity": 0,
        "line-width": ["interpolate", ["linear"], ["zoom"], 3, 2.6, 6, 3.6, 9, 6],
      },
    },
    {
      id: LAYERS.ends,
      type: "circle",
      source: SOURCES.ends,
      paint: {
        "circle-radius": ["match", ["get", "role"], "origin", 6, 7],
        "circle-color": ["match", ["get", "role"], "origin", c.surface, c.accent],
        "circle-stroke-color": ["match", ["get", "role"], "origin", c.accent, c.surface],
        "circle-stroke-width": ["match", ["get", "role"], "origin", 3, 2.5],
      },
    },
    {
      // The two ends of the open route are always named, whatever else the map has room for.
      id: LAYERS.endLabels,
      type: "symbol",
      source: SOURCES.ends,
      layout: {
        "text-field": ["get", "name"],
        "text-font": [...FONTS.bold],
        "text-size": 14,
        "text-variable-anchor": ["top", "bottom", "right", "left"],
        "text-radial-offset": 1,
        "text-allow-overlap": true,
        "text-ignore-placement": true,
        "text-max-width": 9,
      },
      paint: {
        "text-color": c.ink,
        "text-halo-color": c.surface,
        "text-halo-width": 2,
      },
    },
  ];

  const kindMatch = <T extends string | number>(
    region: T,
    district: T,
    foreign: T,
  ): ExpressionSpecification => [
    "match",
    ["get", "kind"],
    "region_centre",
    region,
    "district_town",
    district,
    foreign,
  ];

  // Regional centres are always on the map; smaller towns and places across the border appear
  // only when zoomed in. The open load's two ends are named by their own layer, at any zoom.
  const filters = placeFilters([]);
  const placeLayers = (
    suffix: "" | "-minor",
    filter: ExpressionSpecification,
    minzoom: number,
  ): LayerSpecification[] => [
    {
      id: `${LAYERS.placeDots}${suffix}`,
      type: "circle",
      source: SOURCES.places,
      minzoom,
      filter,
      paint: {
        "circle-radius": kindMatch(3.6, 2.6, 2.6),
        "circle-color": kindMatch(c.ink, c.surface, c.mapLandOther),
        "circle-stroke-color": kindMatch(c.surface, c.ink, c.ink3),
        "circle-stroke-width": kindMatch(1.5, 1.25, 1.25),
      },
    },
    {
      id: `${LAYERS.placeLabels}${suffix}`,
      type: "symbol",
      source: SOURCES.places,
      minzoom,
      filter,
      layout: {
        "text-field": ["get", "name"],
        "text-font": [
          "match",
          ["get", "kind"],
          "region_centre",
          ["literal", [...FONTS.semibold]],
          ["literal", [...FONTS.medium]],
        ],
        "text-size": [
          "interpolate",
          ["linear"],
          ["zoom"],
          3.5,
          kindMatch(11, 9.5, 9.5),
          9,
          kindMatch(14.5, 12.5, 12),
        ],
        // Cities that matter first: a busy label never loses its place to a village.
        "symbol-sort-key": kindMatch(0, 1, 2),
        "text-variable-anchor": ["right", "left", "top", "bottom"],
        "text-radial-offset": 0.7,
        "text-justify": "auto",
        "text-padding": 2,
        "text-max-width": 8,
      },
      paint: {
        "text-color": kindMatch(c.ink, c.ink2, c.ink3),
        "text-halo-color": kindMatch(c.mapLand, c.mapLand, c.mapLandOther),
        "text-halo-width": 1.6,
      },
    },
  ];
  const places: LayerSpecification[] = [
    ...placeLayers("", filters.centres, 0),
    ...placeLayers("-minor", filters.minor, MINOR_PLACES_ZOOM),
  ];

  return {
    version: 8,
    name: `lfm-${theme}`,
    glyphs: glyphsUrl ?? DEFAULT_GLYPHS_URL,
    sources: {
      [SOURCES.countries]: {
        type: "geojson",
        data: countriesUrl ?? DEFAULT_COUNTRIES_URL,
        attribution: "Borders: Natural Earth",
      },
      ...(tilesUrl
        ? {
            [SOURCES.tiles]: {
              type: "vector" as const,
              url: tilesUrl,
              attribution:
                '<a href="https://openfreemap.org" target="_blank" rel="noreferrer">OpenFreeMap</a> ' +
                '<a href="https://www.openmaptiles.org/" target="_blank" rel="noreferrer">© OpenMapTiles</a> ' +
                'Data from <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">OpenStreetMap</a>',
            },
          }
        : {}),
      [SOURCES.routes]: {
        type: "geojson",
        data: { type: "FeatureCollection", features: [] },
        lineMetrics: true,
      },
      [SOURCES.places]: { type: "geojson", data: { type: "FeatureCollection", features: [] } },
      [SOURCES.ends]: { type: "geojson", data: { type: "FeatureCollection", features: [] } },
      [SOURCES.fresh]: { type: "geojson", data: { type: "FeatureCollection", features: [] } },
    },
    layers: [...base, ...detail, ...borders, ...countryLabels, ...routes, ...places],
  };
}
