// Everything the home page reads from the API, as TanStack Query hooks. The map and the list take
// the same filters, so they always describe the same set of loads.

import { keepPreviousData, useInfiniteQuery, useQuery } from "@tanstack/react-query";

import { api } from "../../lib/api/client";
import { unwrap } from "../../lib/api/errors";
import type { components } from "../../lib/api/schema";
import type { Load } from "../../lib/domain";
import type { Filters } from "./filters";

export type LoadMapData = components["schemas"]["LoadMap"];
export type Overview = components["schemas"]["Overview"];
export type LocationSuggestion = components["schemas"]["LocationSuggestion"];
export type RouteStats = components["schemas"]["RouteStats"];

export const PAGE_SIZE = 30;

export const queryKeys = {
  map: (filters: Filters) => ["map", filters] as const,
  list: (filters: Filters) => ["loads", "list", filters] as const,
  load: (id: string) => ["loads", "detail", id] as const,
  overview: ["stats", "overview"] as const,
  routeStats: ["stats", "routes"] as const,
  places: (q: string) => ["locations", q] as const,
};

/** Active loads folded into one entry per route: what the map draws. */
export function useLoadMap(filters: Filters) {
  return useQuery({
    queryKey: queryKeys.map(filters),
    queryFn: async ({ signal }) =>
      unwrap(await api.GET("/api/v1/loads/map", { params: { query: filters }, signal })),
    staleTime: 10_000,
    placeholderData: keepPreviousData,
  });
}

/** The list, newest first, a page at a time. */
export function useLoadList(filters: Filters) {
  return useInfiniteQuery({
    queryKey: queryKeys.list(filters),
    initialPageParam: undefined as string | undefined,
    queryFn: async ({ pageParam, signal }) =>
      unwrap(
        await api.GET("/api/v1/loads", {
          params: { query: { ...filters, limit: PAGE_SIZE, cursor: pageParam } },
          signal,
        }),
      ),
    getNextPageParam: (last) => last.next_cursor ?? undefined,
    staleTime: 10_000,
    placeholderData: keepPreviousData,
  });
}

/** One load by id, for a shared link to a load that is not in the pages fetched so far. */
export function useLoad(id: string | undefined) {
  return useQuery({
    queryKey: queryKeys.load(id ?? ""),
    enabled: id !== undefined,
    retry: false,
    queryFn: async ({ signal }): Promise<Load> =>
      unwrap(
        await api.GET("/api/v1/loads/{public_id}", {
          params: { path: { public_id: id ?? "" } },
          signal,
        }),
      ),
  });
}

export function useOverview() {
  return useQuery({
    queryKey: queryKeys.overview,
    queryFn: async ({ signal }) => unwrap(await api.GET("/api/v1/stats/overview", { signal })),
    refetchInterval: 30_000,
    staleTime: 15_000,
  });
}

/** The busiest routes of the last month: suggestions for the command palette. */
export function useBusiestRoutes(enabled: boolean) {
  return useQuery({
    queryKey: queryKeys.routeStats,
    enabled,
    queryFn: async ({ signal }) =>
      unwrap(
        await api.GET("/api/v1/stats/routes", {
          params: { query: { limit: 8, days: 30 } },
          signal,
        }),
      ),
    staleTime: 5 * 60_000,
  });
}

/** Place autocomplete. Without a query the API returns the regional centres. */
export function usePlaceSearch(q: string, enabled = true) {
  return useQuery({
    queryKey: queryKeys.places(q),
    enabled,
    queryFn: async ({ signal }) =>
      unwrap(await api.GET("/api/v1/locations", { params: { query: { q, limit: 8 } }, signal })),
    staleTime: 5 * 60_000,
    placeholderData: keepPreviousData,
  });
}
