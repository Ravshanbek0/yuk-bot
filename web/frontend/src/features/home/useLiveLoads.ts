// What the live stream does to the page. A new load is folded into the map's counts at once; it
// joins the top of the list only when that cannot move what the reader is looking at, otherwise
// it waits behind a "N new" button. A load that expired leaves the list; the map is refetched
// shortly after, because one expiry says nothing about the others on its route.

import { useQueryClient } from "@tanstack/react-query";
import { useCallback, useEffect, useMemo, useReducer, useRef, type RefObject } from "react";

import type { Load } from "../../lib/domain";
import { matchesFilters, type Filters, type Selection } from "../loads/filters";
import { addLoadToMap, mergeHead } from "../loads/live";
import { queryKeys, type LoadMapData, type Overview } from "../loads/queries";
import { useLoadStream } from "../loads/stream";

/** How long the YANGI tag stays on a card that has just arrived. */
export const FRESH_MS = 6000;
const EXPIRY_REFETCH_MS = 3000;

/** Told by the list: can a card be added at the top without the reader noticing? */
export interface InsertGate {
  /** The list is scrolled to its very top. */
  atTop: boolean;
  /** The pointer is over the list or focus is inside it: someone is reading or about to click. */
  busy: boolean;
}

interface LiveState {
  scope: string;
  head: Load[];
  pending: Load[];
  fresh: string[];
  expired: string[];
}

type Action =
  | { type: "created"; scope: string; load: Load; immediate: boolean }
  | { type: "flush"; scope: string }
  | { type: "expired"; scope: string; ids: string[] }
  | { type: "stale"; scope: string; id: string }
  | { type: "reset"; scope: string };

const empty = (scope: string): LiveState => ({
  scope,
  head: [],
  pending: [],
  fresh: [],
  expired: [],
});

export function reduceLive(previous: LiveState, action: Action): LiveState {
  // The list was asked for something else (other filters): what was gathered no longer applies.
  const state = previous.scope === action.scope ? previous : empty(action.scope);
  switch (action.type) {
    case "created": {
      const known =
        state.head.some((l) => l.public_id === action.load.public_id) ||
        state.pending.some((l) => l.public_id === action.load.public_id);
      if (known) return state;
      return action.immediate
        ? {
            ...state,
            head: [action.load, ...state.head],
            fresh: [...state.fresh, action.load.public_id],
          }
        : { ...state, pending: [action.load, ...state.pending] };
    }
    case "flush":
      return {
        ...state,
        head: [...state.pending, ...state.head],
        fresh: [...state.fresh, ...state.pending.map((l) => l.public_id)],
        pending: [],
      };
    case "expired":
      return {
        ...state,
        head: state.head.filter((l) => !action.ids.includes(l.public_id)),
        pending: state.pending.filter((l) => !action.ids.includes(l.public_id)),
        expired: [...state.expired, ...action.ids],
      };
    case "stale":
      return { ...state, fresh: state.fresh.filter((id) => id !== action.id) };
    case "reset":
      return empty(action.scope);
  }
}

export interface FreshRoute {
  id: string;
  /** A new object for every arrival, so the same route twice in a row still animates twice. */
  nonce: number;
}

interface Options {
  filters: Filters;
  route: Selection["route"] | undefined;
  /** The loads fetched from the API, newest first. */
  fetched: readonly Load[];
  gate: RefObject<InsertGate>;
  onFreshRoute: (route: FreshRoute) => void;
}

export function useLiveLoads({ filters, route, fetched, gate, onFreshRoute }: Options) {
  const client = useQueryClient();
  const scope = useMemo(() => JSON.stringify([filters, route ?? null]), [filters, route]);
  const [state, dispatch] = useReducer(reduceLive, scope, empty);
  const live = state.scope === scope ? state : empty(scope);

  // The handlers read the latest values without being recreated: the stream is opened once.
  const latest = useRef({ filters, route, scope, onFreshRoute });
  useEffect(() => {
    latest.current = { filters, route, scope, onFreshRoute };
  });
  const timers = useRef(new Set<number>());
  useEffect(() => {
    const set = timers.current;
    return () => {
      set.forEach((timer) => {
        window.clearTimeout(timer);
      });
      set.clear();
    };
  }, []);
  const later = useCallback((callback: () => void, ms: number) => {
    const timer = window.setTimeout(() => {
      timers.current.delete(timer);
      callback();
    }, ms);
    timers.current.add(timer);
  }, []);

  const refetchMapSoon = useRef<number | null>(null);

  const stream = useLoadStream({
    onCreated: (load) => {
      const { filters: f, route: r, scope: s, onFreshRoute: announce } = latest.current;
      if (!matchesFilters(load, f)) return;
      client.setQueryData<LoadMapData>(queryKeys.map(f), (map) =>
        map ? addLoadToMap(map, load) : map,
      );
      client.setQueryData<Overview>(queryKeys.overview, (overview) =>
        overview
          ? {
              ...overview,
              active_loads: overview.active_loads + 1,
              posted_last_24h: overview.posted_last_24h + 1,
            }
          : overview,
      );
      announce({ id: `${load.origin.slug}>${load.destination.slug}`, nonce: Date.now() });
      if (!matchesFilters(load, f, r)) return;
      const { atTop, busy } = gate.current;
      dispatch({ type: "created", scope: s, load, immediate: atTop && !busy });
      later(() => {
        dispatch({ type: "stale", scope: s, id: load.public_id });
      }, FRESH_MS);
    },
    onExpired: (ids) => {
      dispatch({ type: "expired", scope: latest.current.scope, ids });
      if (refetchMapSoon.current !== null) return;
      refetchMapSoon.current = window.setTimeout(() => {
        refetchMapSoon.current = null;
        void client.invalidateQueries({ queryKey: ["map"] });
        void client.invalidateQueries({ queryKey: queryKeys.overview });
      }, EXPIRY_REFETCH_MS);
    },
    onResync: () => {
      dispatch({ type: "reset", scope: latest.current.scope });
      void client.invalidateQueries({ queryKey: ["map"] });
      void client.invalidateQueries({ queryKey: ["loads", "list"] });
      void client.invalidateQueries({ queryKey: queryKeys.overview });
    },
  });

  useEffect(
    () => () => {
      if (refetchMapSoon.current !== null) window.clearTimeout(refetchMapSoon.current);
    },
    [],
  );

  const loads = useMemo(
    () => mergeHead(live.head, fetched).filter((l) => !live.expired.includes(l.public_id)),
    [live.head, live.expired, fetched],
  );

  const flush = useCallback(() => {
    dispatch({ type: "flush", scope });
  }, [scope]);

  return {
    loads,
    pending: live.pending.length,
    fresh: live.fresh,
    flush,
    connection: stream.state,
    lastEventAt: stream.lastEventAt,
  };
}
