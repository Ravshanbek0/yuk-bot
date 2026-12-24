// Words for the filters: the place names behind slugs and the text of each active filter chip.

import { dateLabel, formatPrice, formatWeight, placeName } from "../../i18n/format";
import type { MessageKey } from "../../i18n/uz";
import type { Lang, Translate } from "../../i18n/translate";
import type { MapPlace } from "../../lib/domain";
import { usePlaceSearch, type LocationSuggestion } from "../loads/queries";
import type { Filters, FilterGroup } from "../loads/filters";

type Named = Pick<MapPlace, "name_uz" | "name_ru" | "name_en" | "slug">;

/** "ust-ordinskiy" → "Ust Ordinskiy": better than a raw slug while the real name is unknown. */
export function prettifySlug(slug: string): string {
  return slug.replace(/[-_]+/g, " ").replace(/^\p{L}/u, (letter) => letter.toUpperCase());
}

/**
 * The display name of a place known only by its slug (it came from the URL). The map's places
 * answer for free; otherwise one autocomplete request finds it.
 */
export function usePlaceLabel(
  slug: string | undefined,
  places: readonly Named[],
  lang: Lang,
): string | undefined {
  const known = slug === undefined ? undefined : places.find((place) => place.slug === slug);
  const lookup = usePlaceSearch(slug ?? "", slug !== undefined && !known);
  if (slug === undefined) return undefined;
  const found: Named | undefined = known ?? lookup.data?.find((item) => item.slug === slug);
  return found ? placeName(found, lang) : prettifySlug(slug);
}

export function suggestionOption(item: LocationSuggestion, lang: Lang) {
  const region = item.region ? placeName(item.region, lang) : undefined;
  const alias =
    item.matched_alias && item.matched_alias.toLowerCase() !== placeName(item, lang).toLowerCase()
      ? item.matched_alias
      : undefined;
  return { value: item.slug, text: placeName(item, lang), detail: alias ?? region };
}

interface Describe {
  t: Translate;
  lang: Lang;
  origin: string | undefined;
  destination: string | undefined;
}

/** One chip: the field it filters and what it is set to, as short text. */
export function describeGroup(
  group: FilterGroup,
  filters: Filters,
  { t, lang, origin, destination }: Describe,
): { label: string; value: string } {
  const range = (
    low: string | undefined,
    high: string | undefined,
    show: (v: string) => string,
  ) => {
    if (low !== undefined && high !== undefined) {
      return t("chip.range", { from: show(low), to: show(high) });
    }
    if (low !== undefined) return t("chip.from", { value: show(low) });
    return t("chip.to", { value: show(high ?? "") });
  };
  switch (group) {
    case "origin":
      return { label: t("field.origin"), value: origin ?? filters.origin ?? "" };
    case "destination":
      return { label: t("field.destination"), value: destination ?? filters.destination ?? "" };
    case "truck":
      return {
        label: t("field.truck"),
        value: t(`truck.${filters.truck_type ?? "fura"}` as MessageKey),
      };
    case "cargo":
      return {
        label: t("field.cargo"),
        value: t(`cargo.${filters.cargo_type ?? "other"}` as MessageKey),
      };
    case "weight":
      return {
        label: t("field.weight"),
        value: range(filters.weight_min, filters.weight_max, (v) => formatWeight(v, lang, t) ?? v),
      };
    case "pickup":
      return {
        label: t("field.pickup"),
        value: range(filters.pickup_from, filters.pickup_to, (v) => dateLabel(v, t)),
      };
    case "price": {
      const currency = filters.currency ?? "UZS";
      const show = (v: string) => formatPrice(v, currency, lang, t) ?? v;
      if (filters.price_min === undefined && filters.price_max === undefined) {
        return { label: t("field.price"), value: t(`currency.${currency}`) };
      }
      return {
        label: t("field.price"),
        value: range(filters.price_min, filters.price_max, show),
      };
    }
  }
}
