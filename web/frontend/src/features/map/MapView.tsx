import {
  AttributionControl,
  LngLatBounds,
  Map as MapLibreMap,
  type GeoJSONSource,
  setWorkerUrl,
} from "maplibre-gl";
import workerUrl from "maplibre-gl/dist/maplibre-gl-worker.mjs?url";
import "maplibre-gl/dist/maplibre-gl.css";
import type { GeoJSON } from "geojson";
import { useEffect, useRef, useState } from "react";

import type { ThemeName } from "../../design/tokens";
import { useI18n } from "../../i18n/I18nProvider";
import type { Lang } from "../../i18n/translate";
import type { MapPlace, MapRoute } from "../../lib/domain";
import { prefersReducedMotion } from "../../lib/motion";
import { IconButton } from "../../ui/Button";
import { Badge, Banner } from "../../ui/Feedback";
import { Icon } from "../../ui/Icon";
import { endsGeoJson, placesGeoJson, routeId, routesGeoJson } from "./data";
import { LAYERS, MAP_LIMITS, SOURCES, buildMapStyle, placeFilters, routeOpacity } from "./style";

export interface MapViewProps {
  routes: readonly MapRoute[];
  places: readonly MapPlace[];
  theme: ThemeName;
  lang: Lang;
  /** TileJSON URL of the optional vector tile set. Without it the map still shows land, routes and places. */
  tilesUrl?: string | undefined;
  /** The route shown in full: accent colour, both ends marked and named, every other route faded. */
  selectedRouteId?: string | null;
  /** The route under the pointer on the map or in the list. */
  hoveredRouteId?: string | null;
  onSelectRoute?: (id: string | null) => void;
  onHoverRoute?: (id: string | null) => void;
  /** Turn off panning, zooming and hit testing: for the specimens on /design. */
  interactive?: boolean;
  showControls?: boolean;
  /** Show the Demo badge on the map. The page turns it off where the header already carries one. */
  demoBadge?: boolean;
  className?: string;
  /** Space covered by panels (pixels), so the camera never parks a selection behind one. */
  insets?: Partial<Record<"top" | "right" | "bottom" | "left", number>>;
  /**
   * Changes whenever the shown set changes (new filters): the camera then eases to fit all of it.
   * `undefined` means "not settled yet" and is ignored; "" is the unfiltered view.
   */
  fitKey?: string | undefined;
  /** A route that has just received a load: it is drawn once, from origin to destination. */
  freshRoute?: { id: string; nonce: number } | null;
}

// MapLibre finds its worker relative to its own file, which breaks once the bundler has moved
// that file. Naming the worker explicitly works the same in development and in production.
setWorkerUrl(workerUrl);

/** How far from a thin line a pointer still counts as on it, in pixels. */
const HIT_PADDING = 7;

/** Replace the data of a GeoJSON source. MapLibre returns a promise that nothing needs to wait for. */
function setData(map: MapLibreMap, source: string, data: GeoJSON): void {
  void map.getSource<GeoJSONSource>(source)?.setData(data);
}

/** `new Map` throws without WebGL; asking first lets the component render the failure state itself. */
function webglAvailable(): boolean {
  try {
    const canvas = document.createElement("canvas");
    return Boolean(canvas.getContext("webgl2") ?? canvas.getContext("webgl"));
  } catch {
    return false;
  }
}

function pickRoute(map: MapLibreMap, point: { x: number; y: number }): string | null {
  const hits = map.queryRenderedFeatures(
    [
      [point.x - HIT_PADDING, point.y - HIT_PADDING],
      [point.x + HIT_PADDING, point.y + HIT_PADDING],
    ],
    { layers: [LAYERS.routes] },
  );
  // Several arcs can cross under one pointer: take the busiest, which is the one drawn on top.
  let best: { id: string; count: number } | null = null;
  for (const hit of hits) {
    const { id, count } = hit.properties as { id?: string; count?: number };
    if (id && count !== undefined && (!best || count > best.count)) best = { id, count };
  }
  return best?.id ?? null;
}

export default function MapView({
  routes,
  places,
  theme,
  lang,
  tilesUrl,
  selectedRouteId = null,
  hoveredRouteId = null,
  onSelectRoute,
  onHoverRoute,
  interactive = true,
  showControls = true,
  demoBadge = true,
  className,
  insets,
  fitKey,
  freshRoute = null,
}: MapViewProps) {
  const { t } = useI18n();
  const container = useRef<HTMLDivElement>(null);
  const mapRef = useRef<MapLibreMap | null>(null);
  const styleKey = useRef("");
  const [ready, setReady] = useState(false);
  const [failed, setFailed] = useState(() => !webglAvailable());
  const [tilesFailed, setTilesFailed] = useState(false);
  const [zoomState, setZoomState] = useState({ canIn: true, canOut: true });
  const [pointerOnRoute, setPointerOnRoute] = useState(false);

  // The handlers and data the map callbacks read. Kept in a ref so the map is created once.
  const latest = useRef({
    routes,
    places,
    lang,
    selectedRouteId,
    hoveredRouteId,
    onSelectRoute,
    onHoverRoute,
    insets,
  });
  useEffect(() => {
    latest.current = {
      routes,
      places,
      lang,
      selectedRouteId,
      hoveredRouteId,
      onSelectRoute,
      onHoverRoute,
      insets,
    };
  });

  /** Push data, highlight state and opacity into the (re)loaded style. */
  function apply() {
    const map = mapRef.current;
    // `isStyleLoaded()` is false for as long as any tile is still loading, which would make a data
    // change during a pan or a zoom be dropped. What matters is that our own sources exist.
    if (!map?.getSource(SOURCES.routes)) return;
    const { routes, places, lang, selectedRouteId, hoveredRouteId } = latest.current;
    setData(map, SOURCES.routes, routesGeoJson(routes, places));
    setData(map, SOURCES.places, placesGeoJson(places, lang));
    const selected =
      routes.find((route) => routeId(route.origin, route.destination) === selectedRouteId) ?? null;
    setData(map, SOURCES.ends, endsGeoJson(selected, places, lang));
    // The open route names its two ends itself: the ordinary label and dot of those places step aside.
    const filters = placeFilters(selected ? [selected.origin, selected.destination] : []);
    for (const [suffix, filter] of [
      ["", filters.centres],
      ["-minor", filters.minor],
    ] as const) {
      map.setFilter(`${LAYERS.placeDots}${suffix}`, filter);
      map.setFilter(`${LAYERS.placeLabels}${suffix}`, filter);
    }
    map.setFilter(LAYERS.routesHover, ["==", ["get", "id"], hoveredRouteId ?? ""]);
    map.setFilter(LAYERS.routesSelected, ["==", ["get", "id"], selectedRouteId ?? ""]);
    map.setFilter(LAYERS.routesSelectedCasing, ["==", ["get", "id"], selectedRouteId ?? ""]);
    map.setPaintProperty(
      LAYERS.routes,
      "line-opacity",
      routeOpacity(Boolean(hoveredRouteId ?? selectedRouteId)),
    );
  }

  // Create the map once.
  useEffect(() => {
    const element = container.current;
    if (!element || failed) return undefined;
    let map: MapLibreMap;
    try {
      map = new MapLibreMap({
        container: element,
        style: buildMapStyle({ theme, lang, tilesUrl }),
        bounds: MAP_LIMITS.home,
        fitBoundsOptions: { padding: 24 },
        minZoom: MAP_LIMITS.minZoom,
        maxZoom: MAP_LIMITS.maxZoom,
        maxBounds: MAP_LIMITS.maxBounds,
        attributionControl: false,
        dragRotate: false,
        pitchWithRotate: false,
        interactive,
      });
    } catch {
      // The context was lost between the check and here: leave the box empty; the next visit retries.
      return undefined;
    }
    styleKey.current = `${theme}|${lang}|${tilesUrl ?? ""}`;
    mapRef.current = map;
    // Reachable from the browser console and from screenshot scripts; never in a production build.
    if (import.meta.env.DEV) (window as unknown as { __lfmMap?: MapLibreMap }).__lfmMap = map;
    map.touchZoomRotate.disableRotation();
    map.addControl(new AttributionControl({ compact: true }), "bottom-right");

    const syncZoom = () => {
      setZoomState({
        canIn: map.getZoom() < MAP_LIMITS.maxZoom - 0.01,
        canOut: map.getZoom() > MAP_LIMITS.minZoom + 0.01,
      });
    };
    map.on("style.load", apply);
    map.on("load", () => {
      setReady(true);
      syncZoom();
    });
    map.on("zoomend", syncZoom);
    // A camera move that comes from a finger or the mouse: from now on the view is the visitor's.
    map.on("movestart", (event) => {
      if ((event as { originalEvent?: unknown }).originalEvent) touched.current = true;
    });
    map.on("error", (event) => {
      // Tile and glyph hiccups are expected offline; in development say what went wrong.
      if (import.meta.env.DEV) console.warn("[map]", event.error);
      const source = (event as { sourceId?: string }).sourceId;
      if (source === SOURCES.tiles) setTilesFailed(true);
      else if (source === SOURCES.countries) setFailed(true);
    });

    if (interactive) {
      map.on("mousemove", (event) => {
        const id = pickRoute(map, event.point);
        setPointerOnRoute(id !== null);
        if (id !== latest.current.hoveredRouteId) latest.current.onHoverRoute?.(id);
      });
      map.on("mouseout", () => {
        setPointerOnRoute(false);
        if (latest.current.hoveredRouteId) latest.current.onHoverRoute?.(null);
      });
      map.on("click", (event) => {
        latest.current.onSelectRoute?.(pickRoute(map, event.point));
      });
    }

    const observer = new ResizeObserver(() => {
      map.resize();
    });
    observer.observe(element);

    return () => {
      observer.disconnect();
      map.remove();
      mapRef.current = null;
      setReady(false);
    };
    // The map is created once; theme, language and data are applied by the effects below.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [interactive]);

  // Theme, language or tile source changed: a whole new style (the labels' language is part of it).
  useEffect(() => {
    const map = mapRef.current;
    const key = `${theme}|${lang}|${tilesUrl ?? ""}`;
    if (!map || styleKey.current === key) return;
    styleKey.current = key;
    map.setStyle(buildMapStyle({ theme, lang, tilesUrl }), { diff: false });
  }, [theme, lang, tilesUrl]);

  // Data or highlight changed.
  useEffect(() => {
    apply();
  }, [routes, places, lang, selectedRouteId, hoveredRouteId, ready]);

  // Opening a load frames its route: this map exists to show where that one load goes. It happens
  // once per selection, so a data refresh a few seconds later never moves a map the visitor is
  // reading; only the sheet changing height re-frames it, and only while the visitor has not moved
  // the map. Closing the selection returns to the whole shown set (the effect below).
  const framed = useRef<string | null>(null);
  const framedInset = useRef<number | undefined>(undefined);
  const touched = useRef(false);
  const insetBottom = insets?.bottom;
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !ready || !selectedRouteId) return;
    const sameRoute = framed.current === selectedRouteId;
    if (sameRoute && (framedInset.current === insetBottom || touched.current)) return;
    const coordinates = routesGeoJson(
      routes.filter((route) => routeId(route.origin, route.destination) === selectedRouteId),
      places,
    ).features[0]?.geometry.coordinates;
    if (!coordinates?.length) return; // the route is not in the data yet: this runs again when it is
    if (!sameRoute) touched.current = false;
    framed.current = selectedRouteId;
    framedInset.current = insetBottom;
    const bounds = coordinates.reduce(
      (box, point) => box.extend(point as [number, number]),
      new LngLatBounds(coordinates[0] as [number, number], coordinates[0] as [number, number]),
    );
    // On a narrow map the zoom buttons sit in the top-right corner: keep the route's ends clear of them.
    const padding = cameraPadding(72);
    if (map.getContainer().clientWidth < 600) padding.right = Math.max(padding.right, 104);
    map.fitBounds(bounds, {
      padding,
      maxZoom: 7,
      duration: prefersReducedMotion() ? 0 : 500,
    });
  }, [selectedRouteId, ready, routes, places, insetBottom]);

  // Camera padding that keeps the middle of the visible area clear of panels laid over the map.
  function cameraPadding(base: number) {
    const inset = latest.current.insets ?? {};
    return {
      top: base + (inset.top ?? 0),
      right: base + (inset.right ?? 0),
      bottom: base + (inset.bottom ?? 0),
      left: base + (inset.left ?? 0),
    };
  }

  // The filters changed: ease to fit everything that is now shown (or the whole country).
  // The bottom sheet moving to another snap point changes the free area too: fit again for it, but
  // only while the visitor has not moved the map themselves.
  const lastFit = useRef<string | null>(null);
  const lastInset = useRef<number | undefined>(undefined);
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !ready || fitKey === undefined) return;
    // While a route is open the selection effect above owns the camera.
    if (selectedRouteId) {
      lastFit.current = fitKey;
      lastInset.current = insetBottom;
      return;
    }
    const closed = framed.current !== null;
    if (closed) framed.current = null;
    const filtersChanged = lastFit.current !== fitKey || closed;
    const insetChanged = lastInset.current !== insetBottom && !touched.current;
    if (!filtersChanged && !insetChanged) return;
    const first = lastFit.current === null;
    lastFit.current = fitKey;
    lastInset.current = insetBottom;
    if (filtersChanged) touched.current = false;
    const lines = routesGeoJson(latest.current.routes, latest.current.places).features;
    const points = lines.flatMap((feature) => feature.geometry.coordinates as [number, number][]);
    // The first fit is not an animation: the page just opened.
    const duration = first || prefersReducedMotion() ? 0 : 600;
    const first0 = points[0];
    if (!first0 || fitKey === "") {
      map.fitBounds(MAP_LIMITS.home, { padding: cameraPadding(24), duration });
      return;
    }
    const bounds = points.reduce(
      (box, point) => box.extend(point),
      new LngLatBounds(first0, first0),
    );
    map.fitBounds(bounds, { padding: cameraPadding(56), maxZoom: 7, duration });
  }, [fitKey, ready, insetBottom, selectedRouteId]);

  // A new load arrived on a route: draw that route once, then let it fade.
  const drawn = useRef(0);
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !ready || !freshRoute || drawn.current === freshRoute.nonce) return undefined;
    const feature = routesGeoJson(routes, places).features.find(
      (item) => item.properties.id === freshRoute.id,
    );
    if (!feature) return undefined; // the route is not in the data yet: this effect runs again when it is
    drawn.current = freshRoute.nonce;
    const coordinates = feature.geometry.coordinates;
    const total = coordinates.length - 1;
    const reduced = prefersReducedMotion();
    const DRAW_MS = 600;
    const FADE_MS = 1400;
    map.setPaintProperty(LAYERS.routesFresh, "line-opacity-transition", { duration: 0, delay: 0 });
    map.setPaintProperty(LAYERS.routesFresh, "line-opacity", 1);
    let frame = 0;
    const started = performance.now();
    const show = (upTo: number) => {
      const whole = Math.floor(upTo);
      const partial = coordinates.slice(0, whole + 1);
      const next = coordinates[whole + 1];
      const last = coordinates[whole];
      const [x0 = 0, y0 = 0] = last ?? [];
      const [x1 = x0, y1 = y0] = next ?? [];
      if (next && last) {
        const f = upTo - whole;
        partial.push([x0 + (x1 - x0) * f, y0 + (y1 - y0) * f]);
      }
      setData(map, SOURCES.fresh, {
        type: "Feature",
        properties: {},
        geometry: { type: "LineString", coordinates: partial },
      });
    };
    const fade = () => {
      map.setPaintProperty(LAYERS.routesFresh, "line-opacity-transition", {
        duration: reduced ? 0 : FADE_MS,
        delay: reduced ? 900 : 200,
      });
      map.setPaintProperty(LAYERS.routesFresh, "line-opacity", 0);
    };
    if (reduced) {
      show(total);
      fade();
      return undefined;
    }
    const step = (now: number) => {
      const progress = Math.min(1, (now - started) / DRAW_MS);
      show(total * (1 - (1 - progress) ** 3)); // ease out: fast start, soft landing
      if (progress < 1) frame = requestAnimationFrame(step);
      else fade();
    };
    frame = requestAnimationFrame(step);
    return () => {
      cancelAnimationFrame(frame);
    };
  }, [freshRoute, ready, routes, places]);

  return (
    <div
      className={className ? `map ${className}` : "map"}
      data-theme={theme}
      data-hover={pointerOnRoute || undefined}
      data-ready={ready || undefined}
      aria-busy={!ready && !failed}
    >
      <div className="map__canvas" role="application" aria-label={t("map.title")}>
        {/* MapLibre's own stylesheet is unlayered and sets position on the element it owns, so it gets a plain inner box. */}
        <div ref={container} style={{ width: "100%", height: "100%" }} />
      </div>
      {!ready && !failed ? (
        <div className="map__loading" aria-hidden="true">
          <Icon name="spinner" size={24} className="ui-spinner" />
        </div>
      ) : null}
      {failed ? (
        <div className="map__notice">
          <Banner tone="danger">{t("error.hint")}</Banner>
        </div>
      ) : tilesFailed ? (
        <div className="map__notice">
          <Banner tone="info">{t("map.noTiles")}</Banner>
        </div>
      ) : null}
      {showControls && !failed ? (
        <>
          <div className="map__zoom">
            <IconButton
              icon="plus"
              size="md"
              label={t("map.zoomIn")}
              disabled={!zoomState.canIn}
              onClick={() => mapRef.current?.zoomIn({ duration: prefersReducedMotion() ? 0 : 220 })}
            />
            <IconButton
              icon="minus"
              size="md"
              label={t("map.zoomOut")}
              disabled={!zoomState.canOut}
              onClick={() =>
                mapRef.current?.zoomOut({ duration: prefersReducedMotion() ? 0 : 220 })
              }
            />
          </div>
          {demoBadge ? (
            <div className="map__demo">
              <Badge size="sm" tone="ink">
                {t("badge.demo")}
              </Badge>
            </div>
          ) : null}
        </>
      ) : null}
    </div>
  );
}
