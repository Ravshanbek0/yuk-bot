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
import { FreshTag, Skeleton, Stamp } from "../../ui/Feedback";

export function RouteLine({ tone }: { tone?: "stamp" }) {
  return (
    <span className="wb__line" data-tone={tone} aria-hidden="true">
      <i />
      <i />
    </span>
  );
}

function Missing({ label }: { label: string }) {
  return (
    <span className="wb__none" role="img" aria-label={label}>
      —
    </span>
  );
}

interface WaybillCardProps {
  load: Load;
  /** The load is open: the card shows every field, the perforation and the stub. */
  selected?: boolean;
  /** The load has just arrived on the live stream. */
  fresh?: boolean;
  /** The moment the card is drawn at. Passed in, so a screenshot or a test is repeatable. */
  now: Date;
  force?: ForceState;
  onSelect?: (publicId: string) => void;
  onContact?: (publicId: string) => void;
}

const statusTone = { active: "stamp", expired: "warn", closed: "ink" } as const;

export function WaybillCard({
  load,
  selected = false,
  fresh = false,
  now,
  force,
  onSelect,
  onContact,
}: WaybillCardProps) {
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
      className="wb"
      role="option"
      tabIndex={0}
      aria-selected={selected}
      aria-label={summary}
      data-fresh={fresh || undefined}
      data-closed={load.status !== "active" || undefined}
      data-force={force}
      onClick={() => onSelect?.(load.public_id)}
      onKeyDown={onKeyDown}
    >
      <div className="wb__bar">
        <span className="wb__serial">№ {loadSerial(load.public_id)}</span>
        <span>
          {fresh ? (
            <>
              <FreshTag>{t("badge.fresh")}</FreshTag> ·{" "}
            </>
          ) : null}
          {clockTime(load.posted_at)} · {relativeTime(load.posted_at, now, t)}
        </span>
      </div>

      <div className="wb__strip">
        <span className="wb__place" title={origin}>
          {origin}
        </span>
        <RouteLine />
        <span className="wb__place" title={destination}>
          {destination}
        </span>
      </div>

      {selected ? (
        <div className="wb__full">
          <dl className="wb__fields">
            <Field label={t("field.cargo")} value={cargo} missing={missing} />
            <Field label={t("field.weight")} value={weight} missing={missing} />
            <Field label={t("field.truck")} value={truck} missing={missing} />
            <Field label={t("field.pickup")} value={pickup} missing={missing} />
            <Field label={t("field.volume")} value={volume} missing={missing} />
            <div className="wb__field">
              <dt className="ui-label">{t("field.status")}</dt>
              <dd>
                <Stamp tone={statusTone[load.status]} tilt>
                  {t(`load.status.${load.status}` as MessageKey)}
                </Stamp>
              </dd>
            </div>
          </dl>
          <div className="wb__perf" />
          <div className="wb__stub">
            <span className="wb__stubprice" data-missing={price === null || undefined}>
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
        <div className="wb__facts">
          <span>{cargo}</span>
          <span>{weight ?? <Missing label={missing} />}</span>
          <span>{truck ?? <Missing label={missing} />}</span>
          <span className="wb__price">{priceText ?? <Missing label={missing} />}</span>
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
    <div className="wb__field">
      <dt className="ui-label">{label}</dt>
      <dd>{value ?? <Missing label={missing} />}</dd>
    </div>
  );
}

/** The same card with grey boxes where the text goes, so nothing moves when the data arrives. */
export function WaybillSkeleton() {
  return (
    <article className="wb" aria-busy="true" aria-hidden="true">
      <div className="wb__bar">
        <Skeleton width="84px" />
        <Skeleton width="96px" />
      </div>
      <div className="wb__strip">
        <Skeleton width="96px" size="lg" />
        <RouteLine />
        <Skeleton width="104px" size="lg" />
      </div>
      <div className="wb__facts">
        <Skeleton width="72px" />
        <Skeleton width="40px" />
        <Skeleton width="56px" />
        <span className="wb__price">
          <Skeleton width="96px" />
        </span>
      </div>
    </article>
  );
}
