// The state of the home page is the URL: filters, the open load and the picked route. Nothing is
// copied into component state, so Back, a reload and a shared link all show the same view.

import { useCallback, useMemo } from "react";
import { useNavigate, useSearchParams } from "react-router";

import {
  filtersToParams,
  parseFilters,
  parseSelection,
  selectionToParams,
  type Filters,
  type Selection,
} from "../loads/filters";

export interface HomeState {
  filters: Filters;
  selection: Selection;
  /** Replace the filters. Typing in a field must not fill the history, so this never pushes. */
  setFilters: (next: Filters) => void;
  /** Open a load, or close it with `null`. Back closes it again. */
  selectLoad: (id: string | null) => void;
  /** Focus a route, or leave it with `null`. The open load is closed. */
  selectRoute: (route: Selection["route"] | null) => void;
}

export function useHomeState(): HomeState {
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const key = params.toString();
  const filters = useMemo(() => parseFilters(new URLSearchParams(key)), [key]);
  const selection = useMemo(() => parseSelection(new URLSearchParams(key)), [key]);

  const write = useCallback(
    (nextFilters: Filters, nextSelection: Selection, replace: boolean) => {
      const next = selectionToParams(nextSelection, filtersToParams(nextFilters));
      if (next.toString() === key) return;
      // "~" is allowed in a query as it is; the form encoder writes it as %7E, which only makes a
      // shared link harder to read. Navigating with the finished string keeps it as written.
      const search = next.toString().replace(/%7E/gi, "~");
      void navigate({ search: search ? `?${search}` : "" }, { replace });
    },
    [key, navigate],
  );

  const setFilters = useCallback(
    (next: Filters) => {
      // A picked route overrides the origin and destination filters, so changing one leaves it.
      const placeChanged =
        next.origin !== filters.origin || next.destination !== filters.destination;
      const kept: Selection = { ...selection };
      if (placeChanged) delete kept.route;
      write(next, kept, true);
    },
    [filters, selection, write],
  );

  const selectLoad = useCallback(
    (id: string | null) => {
      const next: Selection = { ...selection };
      if (id) next.load = id;
      else delete next.load;
      write(filters, next, false);
    },
    [filters, selection, write],
  );

  const selectRoute = useCallback(
    (route: Selection["route"] | null) => {
      write(filters, route ? { route } : {}, false);
    },
    [filters, write],
  );

  return { filters, selection, setFilters, selectLoad, selectRoute };
}
