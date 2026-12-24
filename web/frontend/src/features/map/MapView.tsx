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
import { Banner, Stamp } from "../../ui/Feedback";
import { Icon } from "../../ui/Icon";
import { endsGeoJson, placesGeoJson, routeId, routesGeoJson } from "./data";
import { LAYERS, MAP_LIMITS, SOURCES, buildMapStyle, routeOpacity } from "./style";

export interface MapViewProps {
  routes: readonly MapRoute[];
  places: readonly MapPlace[];
  theme: ThemeName;
  lang: Lang;
  /** TileJSON URL of the optional vector tile set. Without it the map still shows land, routes and places. */
  tilesUrl?: string | undefined;
  /** The route shown in full: stamp colour, ends marked, others faded. */
  selectedRouteId?: string | null;
  /** The route under the pointer on the map or in the list. */
  hoveredRouteId?: string | null;
  onSelectRoute?: (id: string | null) => void;
  onHoverRoute?: (id: string | null) => void;
  /** Turn off panning, zooming and hit testing: for the specimens on /design. */
  interactive?: boolean;
  showControls?: boolean;
  className?: string;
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
  className,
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
    };
  });

  /** Push data, highlight state and opacity into the (re)loaded style. */
  function apply() {
    const map = mapRef.current;
    if (!map?.isStyleLoaded()) return;
    const { routes, places, lang, selectedRouteId, hoveredRouteId } = latest.current;
    setData(map, SOURCES.routes, routesGeoJson(routes, places));
    setData(map, SOURCES.places, placesGeoJson(places, lang));
    const selected =
      routes.find((route) => routeId(route.origin, route.destination) === selectedRouteId) ?? null;
    setData(map, SOURCES.ends, endsGeoJson(selected, places));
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

  // A selected route that is off screen is brought into view; one already visible is left alone.
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !ready || !selectedRouteId) return;
    const features = routesGeoJson(
      routes.filter((route) => routeId(route.origin, route.destination) === selectedRouteId),
      places,
    ).features;
    const coordinates = features[0]?.geometry.coordinates;
    if (!coordinates?.length) return;
    const bounds = coordinates.reduce(
      (box, point) => box.extend(point as [number, number]),
      new LngLatBounds(coordinates[0] as [number, number], coordinates[0] as [number, number]),
    );
    const view = map.getBounds();
    if (view.contains(bounds.getSouthWest()) && view.contains(bounds.getNorthEast())) return;
    map.fitBounds(bounds, { padding: 72, maxZoom: 7, duration: prefersReducedMotion() ? 0 : 400 });
  }, [selectedRouteId, ready, routes, places]);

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
          <Legend text={t("map.legend")} />
          <div className="map__demo">
            <Stamp size="sm" tone="ink">
              {t("badge.demo")}
            </Stamp>
          </div>
        </>
      ) : null}
    </div>
  );
}

/** Thickness is volume: three sample lines, thin to thick, and the direction cue. */
export function Legend({ text }: { text: string }) {
  return (
    <div className="map__legend">
      <div className="map__legend-row">
        <svg className="map__legend-sample" viewBox="0 0 44 12" aria-hidden="true">
          <line x1="3" y1="2" x2="41" y2="2" strokeWidth="1.2" opacity="0.6" />
          <line x1="3" y1="6" x2="41" y2="6" strokeWidth="2.6" opacity="0.8" />
          <line x1="3" y1="10.2" x2="41" y2="10.2" strokeWidth="4.2" />
        </svg>
        <span>{text}</span>
      </div>
    </div>
  );
}
