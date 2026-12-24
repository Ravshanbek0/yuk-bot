import { useQueryClient } from "@tanstack/react-query";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";

import { useTheme } from "../../design/ThemeProvider";
import { useI18n } from "../../i18n/I18nProvider";
import { useMediaQuery, useNow } from "../../lib/hooks";
import { Button, IconButton } from "../../ui/Button";
import { Dialog } from "../../ui/Dialog";
import { Icon } from "../../ui/Icon";
import { useToast } from "../../ui/ToastProvider";
import { CommandPalette } from "../palette/CommandPalette";
import { LazyMap } from "../map/LazyMap";
import { tilesUrl } from "../map/config";
import { routeId } from "../map/data";
import {
  activeGroups,
  hasFilters,
  toApiQuery,
  withoutGroup,
  type FilterGroup,
} from "../loads/filters";
import { flattenPages } from "../loads/live";
import { useLoad, useLoadList, useLoadMap, useOverview } from "../loads/queries";
import { BottomSheet, type Snap } from "./BottomSheet";
import { FilterChips, type Chip } from "./FilterChips";
import { FilterPanel } from "./FilterPanel";
import { LoadList, type LinkedLoad } from "./LoadList";
import { AppHeader, Totals } from "./AppHeader";
import { describeGroup, usePlaceLabel } from "./labels";
import { useHomeState } from "./useHomeState";
import { useLiveLoads, type FreshRoute, type InsertGate } from "./useLiveLoads";

type Layout = "mobile" | "tablet" | "desktop" | "wide";

/** Four separate layouts, not one that stretches: phone, tablet, laptop and wide screen. */
function useLayout(): Layout {
  const mobile = useMediaQuery("(max-width: 759px)");
  const tablet = useMediaQuery("(min-width: 760px) and (max-width: 1099px)");
  const wide = useMediaQuery("(min-width: 1700px)");
  return mobile ? "mobile" : tablet ? "tablet" : wide ? "wide" : "desktop";
}

export function HomePage() {
  const { lang, t } = useI18n();
  const { theme } = useTheme();
  const toast = useToast();
  const client = useQueryClient();
  const { filters, selection, setFilters, selectLoad, selectRoute } = useHomeState();
  const now = useNow();
  const layout = useLayout();
  const mobile = layout === "mobile";

  const [paletteOpen, setPaletteOpen] = useState(false);
  const [filtersOpen, setFiltersOpen] = useState(false);
  const [snap, setSnap] = useState<Snap>(1);
  const [sheetVisible, setSheetVisible] = useState(0);
  const [mapHover, setMapHover] = useState<string | null>(null);
  const [cardHover, setCardHover] = useState<string | null>(null);
  const [freshRoute, setFreshRoute] = useState<FreshRoute | null>(null);
  const gate = useRef<InsertGate>({ atTop: true, busy: false });

  // ── data ────────────────────────────────────────────────────────────────
  const mapQuery = useLoadMap(filters);
  const listQuery = useLoadList(toApiQuery(filters, selection.route));
  const overview = useOverview();
  const fetched = useMemo(() => flattenPages(listQuery.data?.pages), [listQuery.data]);
  const live = useLiveLoads({
    filters,
    route: selection.route,
    fetched,
    gate,
    onFreshRoute: setFreshRoute,
  });
  const loads = live.loads;

  const places = useMemo(() => mapQuery.data?.places ?? [], [mapQuery.data]);
  const routes = useMemo(() => mapQuery.data?.routes ?? [], [mapQuery.data]);

  // The open load: from the list if it is there, otherwise fetched on its own (a shared link).
  const inList = loads.find((load) => load.public_id === selection.load);
  const detail = useLoad(selection.load && !inList ? selection.load : undefined);
  const openLoad = inList ?? detail.data;
  const linked: LinkedLoad | undefined =
    selection.load && !inList
      ? detail.data
        ? { state: "found", load: detail.data }
        : detail.isError
          ? { state: "missing" }
          : { state: "loading" }
      : undefined;

  // ── what the map highlights ─────────────────────────────────────────────
  const selectedRouteId = openLoad
    ? routeId(openLoad.origin.slug, openLoad.destination.slug)
    : selection.route
      ? routeId(selection.route.origin, selection.route.destination)
      : null;
  const hoveredLoad = cardHover ? loads.find((load) => load.public_id === cardHover) : undefined;
  const hoveredRouteId =
    mapHover ??
    (hoveredLoad ? routeId(hoveredLoad.origin.slug, hoveredLoad.destination.slug) : null);

  // On a phone a pick made on the map must bring the sheet up, or the card it opens is out of sight.
  const raiseSheet = useCallback(() => {
    setSnap((current) => (current === 0 ? 1 : current));
  }, []);
  const selectOnMap = useCallback(
    (id: string | null) => {
      const [origin, destination] = id?.split(">") ?? [];
      if (!id || !origin || !destination || id === selectedRouteId) selectRoute(null);
      else {
        selectRoute({ origin, destination });
        raiseSheet();
      }
    },
    [selectRoute, selectedRouteId, raiseSheet],
  );

  // ── words for the filters ───────────────────────────────────────────────
  const originName = usePlaceLabel(filters.origin, places, lang);
  const destinationName = usePlaceLabel(filters.destination, places, lang);
  const routeFrom = usePlaceLabel(selection.route?.origin, places, lang);
  const routeTo = usePlaceLabel(selection.route?.destination, places, lang);
  const chips: Chip[] = activeGroups(filters).map((group) => ({
    key: group,
    ...describeGroup(group, filters, {
      t,
      lang,
      origin: originName,
      destination: destinationName,
    }),
  }));
  const filtersActive = hasFilters(filters);

  // ── count shown in the header ───────────────────────────────────────────
  const focused = selection.route
    ? routes.find(
        (route) =>
          route.origin === selection.route?.origin &&
          route.destination === selection.route.destination,
      )
    : undefined;
  const count = selection.route ? (focused?.count ?? null) : (mapQuery.data?.total_loads ?? null);

  // ── keyboard: Ctrl/Cmd + K opens the palette from anywhere ──────────────
  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (event.key.toLowerCase() === "k" && (event.ctrlKey || event.metaKey)) {
        event.preventDefault();
        setPaletteOpen((open) => !open);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => {
      window.removeEventListener("keydown", onKey);
    };
  }, []);

  const closePanelOnWide = layout === "wide";
  const showFilterPanel = closePanelOnWide || filtersOpen;

  const clearFilters = () => {
    setFilters({});
  };
  const removeGroup = (key: string) => {
    setFilters(withoutGroup(filters, key as FilterGroup));
  };

  const title = (
    <div className="hm__listhead">
      <h2 className="hm__title">
        {t("list.title")}
        <span className="hm__count" aria-live="polite">
          {count === null ? "" : t("count.loads", { count })}
        </span>
      </h2>
      {layout === "wide" ? null : (
        <Button
          size="sm"
          icon="sliders"
          aria-expanded={mobile ? undefined : filtersOpen}
          aria-controls={mobile ? undefined : "hm-filters"}
          onClick={() => {
            setFiltersOpen((open) => !open);
          }}
        >
          {t("list.filters")}
          {chips.length > 0 ? ` · ${String(chips.length)}` : ""}
        </Button>
      )}
    </div>
  );

  const listBody = (
    <>
      {selection.route ? (
        <div className="hm__route">
          <Icon name="route" size={16} />
          <span>{t("list.routeOnly", { route: `${routeFrom ?? ""} → ${routeTo ?? ""}` })}</span>
          <Button
            size="sm"
            variant="ghost"
            onClick={() => {
              selectRoute(null);
            }}
          >
            {t("list.routeClear")}
          </Button>
        </div>
      ) : null}
      <FilterChips chips={chips} onRemove={removeGroup} />
      <LoadList
        loads={loads}
        status={listQuery.status}
        error={listQuery.error}
        hasNextPage={listQuery.hasNextPage}
        isFetchingNextPage={listQuery.isFetchingNextPage}
        onLoadMore={() => {
          void listQuery.fetchNextPage();
        }}
        selectedId={selection.load}
        linked={linked}
        freshIds={live.fresh}
        pending={live.pending}
        onFlush={live.flush}
        now={now}
        gate={gate}
        filtersActive={filtersActive}
        relax={chips.map((chip) => ({
          group: chip.key as FilterGroup,
          label: chip.label,
          value: chip.value,
        }))}
        offline={live.connection === "offline"}
        onRelax={removeGroup}
        onClearFilters={clearFilters}
        onRetry={() => {
          void client.invalidateQueries({ queryKey: ["loads", "list"] });
        }}
        onSelect={selectLoad}
        onActive={setCardHover}
        onContact={() => {
          toast({ tone: "info", title: t("contact.demoTitle"), message: t("contact.demoText") });
        }}
        onCloseLinked={() => {
          selectLoad(null);
        }}
      />
    </>
  );

  const map = (
    <div className="hm__map">
      <LazyMap
        routes={routes}
        places={places}
        theme={theme}
        lang={lang}
        tilesUrl={tilesUrl}
        selectedRouteId={selectedRouteId}
        hoveredRouteId={hoveredRouteId}
        onSelectRoute={selectOnMap}
        onHoverRoute={setMapHover}
        demoBadge={mobile}
        insets={mobile ? { bottom: sheetVisible } : {}}
        fitKey={
          mapQuery.data && !mapQuery.isPlaceholderData
            ? filtersActive
              ? JSON.stringify(filters)
              : ""
            : undefined
        }
        freshRoute={freshRoute}
        className="hm__mapview"
      />
    </div>
  );

  const filterPanel = <FilterPanel filters={filters} places={places} onChange={setFilters} />;

  return (
    <div className="hm" data-layout={layout}>
      <a className="hm__skip" href="#loads">
        {t("a11y.skip")}
      </a>
      <AppHeader
        compact={mobile}
        onOpenPalette={() => {
          setPaletteOpen(true);
        }}
      />
      <Totals
        overview={overview.data}
        connection={live.connection}
        lastEventAt={live.lastEventAt}
      />

      <main className="hm__main" id="main">
        {layout === "wide" ? (
          <aside className="hm__rail" aria-label={t("list.filters")}>
            <h2 className="hm__railtitle">{t("list.filters")}</h2>
            {filterPanel}
          </aside>
        ) : null}

        {mobile ? (
          <BottomSheet
            snap={snap}
            onSnapChange={setSnap}
            onVisibleChange={setSheetVisible}
            header={title}
          >
            <div className="hm__listbody" id="loads">
              {listBody}
            </div>
          </BottomSheet>
        ) : (
          <section className="hm__list" id="loads" aria-label={t("list.title")}>
            {title}
            {showFilterPanel && layout !== "wide" ? (
              <div className="hm__filters" id="hm-filters">
                {filterPanel}
              </div>
            ) : null}
            {listBody}
          </section>
        )}

        {map}
      </main>

      {mobile ? (
        <Dialog
          open={filtersOpen}
          onClose={() => {
            setFiltersOpen(false);
          }}
          label={t("list.filters")}
          variant="full"
        >
          <div className="hm__sheetfilters">
            <div className="hm__sheetbar">
              <h2 className="hm__title">{t("list.filters")}</h2>
              <IconButton
                icon="close"
                label={t("action.close")}
                onClick={() => {
                  setFiltersOpen(false);
                }}
              />
            </div>
            <div className="hm__sheetbody">{filterPanel}</div>
            <div className="hm__sheetfoot">
              <Button
                variant="primary"
                onClick={() => {
                  setFiltersOpen(false);
                }}
              >
                {count === null ? t("action.close") : t("filters.show", { count })}
              </Button>
            </div>
          </div>
        </Dialog>
      ) : null}

      <CommandPalette
        open={paletteOpen}
        onClose={() => {
          setPaletteOpen(false);
        }}
        onPickOrigin={(slug) => {
          setFilters({ ...filters, origin: slug });
        }}
        onPickDestination={(slug) => {
          setFilters({ ...filters, destination: slug });
        }}
        onPickRoute={(origin, destination) => {
          selectRoute({ origin, destination });
        }}
        onClearFilters={filtersActive ? clearFilters : undefined}
      />
    </div>
  );
}
