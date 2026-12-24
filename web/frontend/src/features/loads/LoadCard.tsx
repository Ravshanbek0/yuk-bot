import type { KeyboardEvent } from "react";

import { useI18n } from "../../i18n/I18nProvider";
import {
  clockTime,
  formatPrice,
  formatVolume,
  formatWeight,
  loadSerial,
  pickupLabel,
  placeName,
  relativeTime,
} from "../../i18n/format";
import type { MessageKey } from "../../i18n/uz";
import type { Load } from "../../lib/domain";
import { Button, type ForceState } from "../../ui/Button";
import { Badge, FreshTag, Skeleton } from "../../ui/Feedback";

/** Origin and destination joined by a line: hollow where the cargo starts, solid where it ends. */
export function RouteLine() {
  return (
    <span className="lc__line" aria-hidden="true">
      <i />
      <i />
    </span>
  );
}

function Missing({ label }: { label: string }) {
  return (
    <span className="lc__none" role="img" aria-label={label}>
      —
    </span>
  );
}

interface LoadCardProps {
  load: Load;
  /** The load is open: the card shows every field and the contact action. */
  selected?: boolean;
  /** The load has just arrived on the live stream. */
  fresh?: boolean;
  /** The moment the card is drawn at. Passed in, so a screenshot or a test is repeatable. */
  now: Date;
  force?: ForceState;
  onSelect?: (publicId: string) => void;
  onContact?: (publicId: string) => void;
  /**
   * The pointer or the keyboard focus is on the card (`publicId`) or has left it (`null`). The
   * page lights up the card's route on the map.
   */
  onActive?: (publicId: string | null) => void;
  /** In a list only one card is in the tab order; the arrow keys move between cards. */
  tabIndex?: number;
}

const statusTone = { active: "accent", expired: "warn", closed: "ink" } as const;

export function LoadCard({
  load,
  selected = false,
  fresh = false,
  now,
  force,
  onSelect,
  onContact,
  onActive,
  tabIndex = 0,
}: LoadCardProps) {
  const { lang, t } = useI18n();
  const origin = placeName(load.origin, lang);
  const destination = placeName(load.destination, lang);
  const cargo = t(`cargo.${load.cargo_type}` as MessageKey);
  const truck = load.truck_type ? t(`truck.${load.truck_type}` as MessageKey) : null;
  const weight = formatWeight(load.weight_tons, lang, t);
  const volume = formatVolume(load.volume_m3, lang, t);
  const pickup = pickupLabel(load.pickup_date, now, t);
  const price = formatPrice(load.price_amount, load.price_currency, lang, t);
  const missing = t("load.missing");
  const priceText = price ?? (load.price_negotiable ? t("load.price.negotiable") : null);

  const summary = [
    t("map.route", { from: origin, to: destination }),
    cargo,
    weight,
    truck,
    priceText,
  ]
    .filter((part): part is string => part !== null)
    .join(", ");

  function onKeyDown(event: KeyboardEvent<HTMLElement>) {
    if (event.target !== event.currentTarget) return;
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      onSelect?.(load.public_id);
    }
  }

  return (
    <article
      className="lc"
      role="option"
      tabIndex={tabIndex}
      aria-selected={selected}
      aria-label={summary}
      data-load={load.public_id}
      data-fresh={fresh || undefined}
      data-closed={load.status !== "active" || undefined}
      data-force={force}
      onClick={() => onSelect?.(load.public_id)}
      onKeyDown={onKeyDown}
      onPointerEnter={() => onActive?.(load.public_id)}
      onPointerLeave={() => onActive?.(null)}
      onFocus={(event) => {
        if (event.target === event.currentTarget) onActive?.(load.public_id);
      }}
      onBlur={(event) => {
        if (event.target === event.currentTarget) onActive?.(null);
      }}
    >
      <div className="lc__bar">
        <span className="lc__serial">№ {loadSerial(load.public_id)}</span>
        <span className="lc__time">
          {fresh ? <FreshTag>{t("badge.fresh")}</FreshTag> : null}
          <span>
            {clockTime(load.posted_at)} · {relativeTime(load.posted_at, now, t)}
          </span>
        </span>
      </div>

      <div className="lc__route">
        <span className="lc__place" title={origin}>
          {origin}
        </span>
        <RouteLine />
        <span className="lc__place" title={destination}>
          {destination}
        </span>
      </div>

      {selected ? (
        <div className="lc__full">
          <dl className="lc__fields">
            <Field label={t("field.cargo")} value={cargo} missing={missing} />
            <Field label={t("field.weight")} value={weight} missing={missing} />
            <Field label={t("field.truck")} value={truck} missing={missing} />
            <Field label={t("field.pickup")} value={pickup} missing={missing} />
            <Field label={t("field.volume")} value={volume} missing={missing} />
            <div className="lc__field">
              <dt className="ui-label">{t("field.status")}</dt>
              <dd>
                <Badge tone={statusTone[load.status]}>
                  {t(`load.status.${load.status}` as MessageKey)}
                </Badge>
              </dd>
            </div>
          </dl>
          <div className="lc__foot">
            <span className="lc__footprice" data-missing={price === null || undefined}>
              {price ?? (load.price_negotiable ? t("load.price.negotiable") : t("load.price.none"))}
            </span>
            <Button
              variant="primary"
              iconEnd="arrow"
              wrap
              onClick={(event) => {
                event.stopPropagation();
                onContact?.(load.public_id);
              }}
            >
              {t("load.contact")}
            </Button>
          </div>
        </div>
      ) : (
        <div className="lc__facts">
          <span className="lc__chip">{cargo}</span>
          <span className="lc__chip">{weight ?? <Missing label={missing} />}</span>
          <span className="lc__chip">{truck ?? <Missing label={missing} />}</span>
          <span className="lc__price">{priceText ?? <Missing label={missing} />}</span>
        </div>
      )}
    </article>
  );
}

function Field({
  label,
  value,
  missing,
}: {
  label: string;
  value: string | null;
  missing: string;
}) {
  return (
    <div className="lc__field">
      <dt className="ui-label">{label}</dt>
      <dd>{value ?? <Missing label={missing} />}</dd>
    </div>
  );
}

/** The same card with grey boxes where the text goes, so nothing moves when the data arrives. */
export function LoadSkeleton() {
  return (
    <article className="lc" aria-busy="true" aria-hidden="true">
      <div className="lc__bar">
        <Skeleton width="72px" />
        <Skeleton width="96px" />
      </div>
      <div className="lc__route">
        <Skeleton width="96px" size="lg" />
        <RouteLine />
        <Skeleton width="104px" size="lg" />
      </div>
      <div className="lc__facts">
        <Skeleton width="64px" />
        <Skeleton width="40px" />
        <Skeleton width="48px" />
        <span className="lc__price">
          <Skeleton width="96px" />
        </span>
      </div>
    </article>
  );
}
