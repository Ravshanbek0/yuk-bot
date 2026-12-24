import { useEffect, useRef, useState } from "react";

import { useI18n } from "../../i18n/I18nProvider";
import type { MessageKey } from "../../i18n/uz";
import { cargoTypes, truckTypes, type MapPlace } from "../../lib/domain";
import { useDebounced } from "../../lib/hooks";
import { Button } from "../../ui/Button";
import { Combobox } from "../../ui/Combobox";
import { Select, TextField } from "../../ui/Field";
import { cleanDecimal, hasFilters, withoutGroup, type Filters } from "../loads/filters";
import { usePlaceSearch } from "../loads/queries";
import { suggestionOption, usePlaceLabel } from "./labels";

interface FilterPanelProps {
  filters: Filters;
  /** Places of the loads on the map: they name a place that came from the URL. */
  places: readonly MapPlace[];
  onChange: (next: Filters) => void;
}

/** Set `key` to `value`, or remove it when the value is empty. */
function patch<K extends keyof Filters>(filters: Filters, key: K, value: Filters[K] | ""): Filters {
  if (value === undefined || value === "") {
    return Object.fromEntries(Object.entries(filters).filter(([k]) => k !== key));
  }
  return { ...filters, [key]: value };
}

function PlaceField({
  label,
  slug,
  places,
  onPick,
}: {
  label: string;
  slug: string | undefined;
  places: readonly MapPlace[];
  onPick: (slug: string | undefined) => void;
}) {
  const { lang, t } = useI18n();
  const [query, setQuery] = useState<string | null>(null);
  const debounced = useDebounced(query ?? "", 160);
  const search = usePlaceSearch(debounced, query !== null);
  const name = usePlaceLabel(slug, places, lang);
  return (
    <Combobox
      label={label}
      placeholder={t("filters.place")}
      value={slug !== undefined && name !== undefined ? { value: slug, text: name } : null}
      options={(search.data ?? []).map((item) => suggestionOption(item, lang))}
      loading={search.isFetching && query !== null}
      noResultsLabel={t("combo.noResults")}
      clearLabel={t("search.clear")}
      onQueryChange={setQuery}
      onSelect={(option) => {
        onPick(option?.value);
      }}
    />
  );
}

/**
 * A number the person types. What they type stays as typed until the field loses focus; a valid
 * number is applied after a short pause, an invalid one is left alone and flagged.
 */
function NumberField({
  label,
  unit,
  value,
  digits,
  onCommit,
  error,
}: {
  label: string;
  unit?: string | undefined;
  value: string | undefined;
  digits: number;
  onCommit: (value: string | undefined) => void;
  error?: string | undefined;
}) {
  const { t } = useI18n();
  const [draft, setDraft] = useState<string | null>(null);
  const debounced = useDebounced(draft, 450);
  const commit = useRef(onCommit);
  useEffect(() => {
    commit.current = onCommit;
  });
  const apply = (text: string) => {
    if (text.trim() === "") commit.current(undefined);
    else {
      const clean = cleanDecimal(text, digits);
      if (clean !== null) commit.current(clean);
    }
  };
  useEffect(() => {
    if (debounced !== null) apply(debounced);
    // `apply` only reads refs and `digits`; the pause is what triggers it.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [debounced]);

  const shown = draft ?? value?.replace(".", ",") ?? "";
  const invalid = draft !== null && draft.trim() !== "" && cleanDecimal(draft, digits) === null;
  return (
    <TextField
      label={label}
      unit={unit}
      value={shown}
      inputMode="decimal"
      autoComplete="off"
      error={invalid ? t("field.errorNumber") : error}
      onChange={(event) => {
        setDraft(event.target.value);
      }}
      onBlur={() => {
        // Leaving the field applies what was typed at once instead of waiting for the pause.
        if (draft !== null) apply(draft);
        setDraft(null);
      }}
    />
  );
}

function LabeledSelect({
  label,
  value,
  options,
  onChange,
}: {
  label: string;
  value: string;
  options: readonly { value: string; text: string }[];
  onChange: (value: string) => void;
}) {
  return (
    <div className="ui-field fp__select">
      <span className="ui-label" aria-hidden="true">
        {label}
      </span>
      <Select
        label={label}
        value={value}
        options={options}
        onChange={(event) => {
          onChange(event.target.value);
        }}
      />
    </div>
  );
}

export function FilterPanel({ filters, places, onChange }: FilterPanelProps) {
  const { t } = useI18n();
  const any = { value: "", text: t("filters.any") };
  const weightOrder =
    filters.weight_min !== undefined &&
    filters.weight_max !== undefined &&
    Number(filters.weight_min) > Number(filters.weight_max);

  return (
    <div className="fp">
      <PlaceField
        label={t("field.origin")}
        slug={filters.origin}
        places={places}
        onPick={(slug) => {
          onChange(patch(filters, "origin", slug ?? ""));
        }}
      />
      <PlaceField
        label={t("field.destination")}
        slug={filters.destination}
        places={places}
        onPick={(slug) => {
          onChange(patch(filters, "destination", slug ?? ""));
        }}
      />

      <div className="fp__pair">
        <LabeledSelect
          label={t("field.truck")}
          value={filters.truck_type ?? ""}
          options={[
            any,
            ...truckTypes.map((v) => ({ value: v, text: t(`truck.${v}` as MessageKey) })),
          ]}
          onChange={(value) => {
            const next = truckTypes.find((v) => v === value);
            onChange(patch(filters, "truck_type", next ?? ""));
          }}
        />
        <LabeledSelect
          label={t("field.cargo")}
          value={filters.cargo_type ?? ""}
          options={[
            any,
            ...cargoTypes.map((v) => ({ value: v, text: t(`cargo.${v}` as MessageKey) })),
          ]}
          onChange={(value) => {
            const next = cargoTypes.find((v) => v === value);
            onChange(patch(filters, "cargo_type", next ?? ""));
          }}
        />
      </div>

      <fieldset className="fp__group">
        <legend className="ui-label">{t("field.weight")}</legend>
        <div className="fp__pair">
          <NumberField
            label={t("filters.from")}
            unit={t("unit.ton")}
            value={filters.weight_min}
            digits={5}
            onCommit={(value) => {
              onChange(patch(filters, "weight_min", value ?? ""));
            }}
          />
          <NumberField
            label={t("filters.to")}
            unit={t("unit.ton")}
            value={filters.weight_max}
            digits={5}
            error={weightOrder ? t("field.errorRange") : undefined}
            onCommit={(value) => {
              onChange(patch(filters, "weight_max", value ?? ""));
            }}
          />
        </div>
      </fieldset>

      <fieldset className="fp__group">
        <legend className="ui-label">{t("field.pickup")}</legend>
        <div className="fp__pair">
          <TextField
            label={t("filters.from")}
            type="date"
            value={filters.pickup_from ?? ""}
            max={filters.pickup_to}
            onChange={(event) => {
              onChange(patch(filters, "pickup_from", event.target.value));
            }}
          />
          <TextField
            label={t("filters.to")}
            type="date"
            value={filters.pickup_to ?? ""}
            min={filters.pickup_from}
            onChange={(event) => {
              onChange(patch(filters, "pickup_to", event.target.value));
            }}
          />
        </div>
      </fieldset>

      <fieldset className="fp__group">
        <legend className="ui-label">{t("field.price")}</legend>
        <LabeledSelect
          label={t("filters.currency")}
          value={filters.currency ?? ""}
          options={[any, { value: "UZS", text: t("currency.UZS") }, { value: "USD", text: "USD" }]}
          onChange={(value) => {
            if (value === "UZS" || value === "USD") {
              onChange({ ...filters, currency: value });
            } else {
              // No currency means no price filter: sums and dollars are never mixed.
              onChange(withoutGroup(filters, "price"));
            }
          }}
        />
        {filters.currency ? (
          <div className="fp__pair">
            <NumberField
              label={t("filters.from")}
              value={filters.price_min}
              digits={12}
              onCommit={(value) => {
                onChange(patch(filters, "price_min", value ?? ""));
              }}
            />
            <NumberField
              label={t("filters.to")}
              value={filters.price_max}
              digits={12}
              onCommit={(value) => {
                onChange(patch(filters, "price_max", value ?? ""));
              }}
            />
          </div>
        ) : null}
      </fieldset>

      {hasFilters(filters) ? (
        <Button
          variant="ghost"
          icon="close"
          size="sm"
          onClick={() => {
            onChange({});
          }}
        >
          {t("action.clearFilters")}
        </Button>
      ) : null}
    </div>
  );
}
