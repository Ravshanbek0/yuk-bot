// The filters of the home page. They live in the URL, so any view can be shared, which makes the
// URL untrusted input: every value is checked here and dropped when it is not valid. The same
// filters are sent to the API and, for a load that arrives on the live stream, checked again
// on the client (`matchesFilters`), so the list and the map keep showing one set.

import {
  cargoTypes,
  truckTypes,
  type CargoType,
  type Load,
  type TruckType,
} from "../../lib/domain";

export interface Filters {
  origin?: string;
  destination?: string;
  truck_type?: TruckType;
  cargo_type?: CargoType;
  weight_min?: string;
  weight_max?: string;
  pickup_from?: string;
  pickup_to?: string;
  currency?: "UZS" | "USD";
  price_min?: string;
  price_max?: string;
}

/** What is open on the page, as opposed to what is filtered. */
export interface Selection {
  /** public_id of the open load. */
  load?: string;
  /** A route picked on the map: origin and destination slugs. */
  route?: { origin: string; destination: string };
}

export const filterKeys = [
  "origin",
  "destination",
  "truck_type",
  "cargo_type",
  "weight_min",
  "weight_max",
  "pickup_from",
  "pickup_to",
  "currency",
  "price_min",
  "price_max",
] as const satisfies readonly (keyof Filters)[];

const SLUG = /^[-a-zA-Z0-9_]{1,64}$/;
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const DATE = /^\d{4}-\d{2}-\d{2}$/;

/** Accept "12,5" as well as "12.5"; the API wants a dot, at most `max` digits before it. */
export function cleanDecimal(
  value: string | null | undefined,
  maxIntDigits: number,
): string | null {
  if (value === null || value === undefined) return null;
  const text = value.trim().replace(",", ".");
  const match = /^(\d+)(?:\.(\d{1,2}))?$/.exec(text);
  const whole = match?.[1];
  if (!match || whole === undefined || whole.length > maxIntDigits) return null;
  return match[2] === undefined ? String(Number(whole)) : `${String(Number(whole))}.${match[2]}`;
}

function validDate(value: string | null): string | null {
  if (value === null || !DATE.test(value)) return null;
  const parsed = new Date(`${value}T00:00:00Z`);
  return Number.isNaN(parsed.getTime()) || parsed.toISOString().slice(0, 10) !== value
    ? null
    : value;
}

function oneOf<T extends string>(value: string | null, allowed: readonly T[]): T | null {
  return allowed.find((item) => item === value) ?? null;
}

/** Read filters from a query string. Anything invalid or contradictory is silently dropped. */
export function parseFilters(params: URLSearchParams): Filters {
  const filters: Filters = {};
  for (const key of ["origin", "destination"] as const) {
    const value = params.get(key);
    if (value !== null && SLUG.test(value)) filters[key] = value;
  }
  const truck = oneOf(params.get("truck_type"), truckTypes);
  if (truck) filters.truck_type = truck;
  const cargo = oneOf(params.get("cargo_type"), cargoTypes);
  if (cargo) filters.cargo_type = cargo;

  const range = (low: string, high: string, digits: number) => {
    const min = cleanDecimal(params.get(low), digits);
    const max = cleanDecimal(params.get(high), digits);
    // A range the API would refuse (400) is dropped here instead.
    if (min !== null && max !== null && Number(min) > Number(max)) return [min, null] as const;
    return [min, max] as const;
  };
  const [wMin, wMax] = range("weight_min", "weight_max", 5);
  if (wMin !== null) filters.weight_min = wMin;
  if (wMax !== null) filters.weight_max = wMax;

  const from = validDate(params.get("pickup_from"));
  const to = validDate(params.get("pickup_to"));
  if (from !== null) filters.pickup_from = from;
  if (to !== null && (from === null || to >= from)) filters.pickup_to = to;

  const currency = oneOf(params.get("currency"), ["UZS", "USD"] as const);
  const [pMin, pMax] = range("price_min", "price_max", 12);
  // Sums and dollars are different quantities: a price needs its currency.
  if (currency) {
    filters.currency = currency;
    if (pMin !== null) filters.price_min = pMin;
    if (pMax !== null) filters.price_max = pMax;
  }
  return filters;
}

export function filtersToParams(filters: Filters, into = new URLSearchParams()): URLSearchParams {
  for (const key of filterKeys) {
    const value = filters[key];
    if (value !== undefined && value !== "") into.set(key, value);
  }
  return into;
}

export function parseSelection(params: URLSearchParams): Selection {
  const selection: Selection = {};
  const load = params.get("load");
  if (load !== null && UUID.test(load)) selection.load = load.toLowerCase();
  const route = params.get("route");
  const [origin, destination, extra] = route?.split("~") ?? [];
  if (origin && destination && extra === undefined && SLUG.test(origin) && SLUG.test(destination)) {
    selection.route = { origin, destination };
  }
  return selection;
}

export function selectionToParams(selection: Selection, into = new URLSearchParams()) {
  if (selection.load) into.set("load", selection.load);
  if (selection.route)
    into.set("route", `${selection.route.origin}~${selection.route.destination}`);
  return into;
}

/** The query the API takes: filters, plus the picked route which narrows the list only. */
export function toApiQuery(filters: Filters, route?: Selection["route"]): Filters {
  const query: Filters = { ...filters };
  if (route) {
    query.origin = route.origin;
    query.destination = route.destination;
  }
  return query;
}

/** Groups of filters as the user thinks of them: weight is one chip, not two. */
export type FilterGroup =
  "origin" | "destination" | "truck" | "cargo" | "weight" | "pickup" | "price";

export const filterGroupKeys: Record<FilterGroup, readonly (keyof Filters)[]> = {
  origin: ["origin"],
  destination: ["destination"],
  truck: ["truck_type"],
  cargo: ["cargo_type"],
  weight: ["weight_min", "weight_max"],
  pickup: ["pickup_from", "pickup_to"],
  price: ["currency", "price_min", "price_max"],
};

export function activeGroups(filters: Filters): FilterGroup[] {
  return (Object.keys(filterGroupKeys) as FilterGroup[]).filter((group) =>
    filterGroupKeys[group].some((key) => filters[key] !== undefined),
  );
}

export function withoutGroup(filters: Filters, group: FilterGroup): Filters {
  const drop = new Set<string>(filterGroupKeys[group]);
  return Object.fromEntries(Object.entries(filters).filter(([key]) => !drop.has(key)));
}

export function hasFilters(filters: Filters): boolean {
  return activeGroups(filters).length > 0;
}

/**
 * Would the server return this load for these filters? A load that does not state a value
 * (no weight, no price) never matches a filter on that value, as on the server.
 */
export function matchesFilters(load: Load, filters: Filters, route?: Selection["route"]): boolean {
  if (load.status !== "active") return false;
  const origin = route?.origin ?? filters.origin;
  const destination = route?.destination ?? filters.destination;
  if (origin && load.origin.slug !== origin) return false;
  if (destination && load.destination.slug !== destination) return false;
  if (filters.truck_type && load.truck_type !== filters.truck_type) return false;
  if (filters.cargo_type && load.cargo_type !== filters.cargo_type) return false;

  if (filters.weight_min !== undefined || filters.weight_max !== undefined) {
    if (load.weight_tons === null) return false;
    const weight = Number(load.weight_tons);
    if (filters.weight_min !== undefined && weight < Number(filters.weight_min)) return false;
    if (filters.weight_max !== undefined && weight > Number(filters.weight_max)) return false;
  }
  if (filters.pickup_from !== undefined || filters.pickup_to !== undefined) {
    if (load.pickup_date === null) return false;
    if (filters.pickup_from !== undefined && load.pickup_date < filters.pickup_from) return false;
    if (filters.pickup_to !== undefined && load.pickup_date > filters.pickup_to) return false;
  }
  if (filters.currency !== undefined) {
    if (load.price_currency !== filters.currency) return false;
    if (filters.price_min !== undefined || filters.price_max !== undefined) {
      if (load.price_amount === null) return false;
      const price = Number(load.price_amount);
      if (filters.price_min !== undefined && price < Number(filters.price_min)) return false;
      if (filters.price_max !== undefined && price > Number(filters.price_max)) return false;
    }
  }
  return true;
}
