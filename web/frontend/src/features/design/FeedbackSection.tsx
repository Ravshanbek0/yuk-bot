import { useState } from "react";

import { useI18n } from "../../i18n/I18nProvider";
import { formatNumber } from "../../i18n/translate";
import { Button } from "../../ui/Button";
import {
  Banner,
  ConnectionStatus,
  FreshTag,
  Skeleton,
  Stamp,
  Stat,
  StatePanel,
  Toast,
  Tooltip,
  type ConnectionState,
} from "../../ui/Feedback";
import { IconButton } from "../../ui/Button";
import { FieldChip } from "../../ui/Field";
import { useToast } from "../../ui/ToastProvider";
import { Section, Spec, States } from "./Specimen";
import { fixtures } from "./fixtures";

const noop = () => undefined;

export function FeedbackSection() {
  const { t, lang } = useI18n();
  const toast = useToast();
  const [shown, setShown] = useState(fixtures.overview.activeLoads);
  const [loadingStat, setLoadingStat] = useState(false);
  const labels: Record<ConnectionState, string> = {
    live: t("status.live"),
    reconnecting: t("status.reconnecting"),
    offline: t("status.offline"),
  };
  const fmt = (value: number) => formatNumber(value, lang);
  const [filters, setFilters] = useState(["origin", "destination", "weight"]);

  return (
    <Section
      id="feedback"
      title="Status and feedback"
      lead="The product is live, so it has to say plainly when it is, when it is catching up, and when it is not. Loading, empty, error, offline and reconnecting each have a design."
    >
      <Spec
        title="Connection status"
        note="The live dot is the one thing that blinks, in opacity only. Reconnecting and offline change the icon as well as the colour."
      >
        <States
          items={[
            [
              "live",
              <ConnectionStatus
                state="live"
                labels={labels}
                detail={t("status.lastUpdate", { time: "15:51" })}
              />,
            ],
            ["reconnecting", <ConnectionStatus state="reconnecting" labels={labels} />],
            [
              "offline",
              <ConnectionStatus
                state="offline"
                labels={labels}
                detail={t("status.lastUpdate", { time: "15:42" })}
              />,
            ],
          ]}
        />
      </Spec>

      <Spec
        title="Stamp and tags"
        note="A stamp is pressed on the document: a status, DEMO, a new arrival. It tilts at most once per card."
      >
        <States
          items={[
            ["live", <Stamp>{t("load.status.active")}</Stamp>],
            ["live, tilted", <Stamp tilt>{t("load.status.active")}</Stamp>],
            [
              "expired",
              <Stamp tone="warn" tilt>
                {t("load.status.expired")}
              </Stamp>,
            ],
            ["closed", <Stamp tone="ink">{t("load.status.closed")}</Stamp>],
            ["error", <Stamp tone="danger">{t("status.offline")}</Stamp>],
            ["ok", <Stamp tone="ok">OK</Stamp>],
            [
              "demo, small",
              <Stamp size="sm" tone="ink">
                {t("badge.demo")}
              </Stamp>,
            ],
            ["new", <FreshTag>{t("badge.fresh")}</FreshTag>],
          ]}
        />
      </Spec>

      <Spec
        title="Banner"
        note="Inline, in the flow, never over content. Info, success, warning and danger each have an icon."
      >
        <div className="ds-states">
          <div className="ds-state" data-wide="true">
            <Banner tone="info">{t("demo.note")}</Banner>
            <p className="ds-caption">info</p>
          </div>
          <div className="ds-state" data-wide="true">
            <Banner tone="ok" title="OK">
              {t("search.found", { count: 12 })}
            </Banner>
            <p className="ds-caption">success, with a title</p>
          </div>
          <div className="ds-state" data-wide="true">
            <Banner tone="warn">{t("offline.banner")}</Banner>
            <p className="ds-caption">offline</p>
          </div>
          <div className="ds-state" data-wide="true">
            <Banner
              tone="danger"
              title={t("error.title")}
              action={
                <Button size="sm" icon="refresh">
                  {t("action.retry")}
                </Button>
              }
            >
              {t("error.hint")}
            </Banner>
            <p className="ds-caption">danger, with an action</p>
          </div>
        </div>
      </Spec>

      <Spec
        title="Toast"
        note="For events the visitor did not cause, such as a new load arriving. At most three at a time; a danger toast stays until it is closed. Click to try it."
      >
        <States
          items={[
            [
              "live",
              <Toast
                tone="live"
                closeLabel={t("action.close")}
                onClose={noop}
                action={
                  <Button size="sm" variant="ghost">
                    {t("load.showOnMap")}
                  </Button>
                }
              >
                {t("load.new", { route: "Toshkent → Samarqand" })}
              </Toast>,
              "wide",
            ],
            [
              "info",
              <Toast closeLabel={t("action.close")} onClose={noop}>
                {t("demo.note")}
              </Toast>,
              "wide",
            ],
            [
              "success",
              <Toast tone="ok" closeLabel={t("action.close")} onClose={noop}>
                {t("search.found", { count: 7 })}
              </Toast>,
              "wide",
            ],
            [
              "danger",
              <Toast
                tone="danger"
                title={t("error.title")}
                closeLabel={t("action.close")}
                onClose={noop}
              >
                {t("error.hint")}
              </Toast>,
              "wide",
            ],
          ]}
        />
        <div className="ds-states">
          <Button
            icon="route"
            onClick={() => {
              toast({
                tone: "live",
                message: t("load.new", { route: "Fargʻona → Toshkent" }),
                action: { label: t("load.showOnMap"), onClick: noop },
              });
            }}
          >
            {t("load.new", { route: "…" })}
          </Button>
          <Button
            icon="alert"
            onClick={() => {
              toast({ tone: "danger", title: t("error.title"), message: t("error.hint") });
            }}
          >
            {t("error.title")}
          </Button>
        </div>
      </Spec>

      <Spec
        title="Skeleton and figures"
        note="A skeleton has the same boxes as the real thing, so nothing moves when data arrives. A figure keeps a reserved width and dims for an instant when it changes."
      >
        <States
          items={[
            ["line", <Skeleton width="160px" />],
            ["heading", <Skeleton width="120px" size="lg" />],
            ["figure: loading", <Stat value={null} label={t("ledger.last24h")} format={fmt} />],
            [
              "figure: loaded",
              <Stat value={shown} label={t("ledger.loads", { count: shown })} format={fmt} />,
            ],
          ]}
        />
        <div className="ds-states">
          <Button
            icon="plus"
            onClick={() => {
              setShown((value) => value + 7);
            }}
          >
            +7
          </Button>
          <Button
            icon="refresh"
            onClick={() => {
              setLoadingStat(true);
              window.setTimeout(() => {
                setLoadingStat(false);
              }, 900);
            }}
          >
            {t("status.reconnecting")}
          </Button>
          <Stat value={loadingStat ? null : shown} label={t("ledger.last24h")} format={fmt} />
        </div>
      </Spec>

      <Spec
        title="Empty and error panels"
        note="Every dead end offers the next step: relax a filter, wait, retry."
      >
        <div className="ds-states">
          <div className="ds-state" data-wide="true">
            <StatePanel icon="search" title={t("empty.search.title")} hint={t("empty.search.hint")}>
              <span className="ui-label">{t("empty.search.relax")}</span>
              {filters.map((id) => (
                <div key={id} style={{ width: 128 }}>
                  <FieldChip
                    label={t(`field.${id as "origin" | "destination" | "weight"}`)}
                    value={
                      id === "weight"
                        ? t("field.weightFrom", { value: 10 })
                        : id === "origin"
                          ? "Fargʻona"
                          : "Toshkent"
                    }
                    removeLabel={t("field.remove", { field: id })}
                    onRemove={() => {
                      setFilters((current) => current.filter((value) => value !== id));
                    }}
                  />
                </div>
              ))}
              {filters.length === 0 ? (
                <Button
                  onClick={() => {
                    setFilters(["origin", "destination", "weight"]);
                  }}
                  icon="refresh"
                >
                  {t("action.clearFilters")}
                </Button>
              ) : null}
            </StatePanel>
            <p className="ds-caption">no results (live: remove a filter)</p>
          </div>
          <div className="ds-state" data-wide="true">
            <StatePanel icon="list" title={t("empty.list.title")} hint={t("empty.list.hint")} />
            <p className="ds-caption">empty list</p>
          </div>
          <div className="ds-state" data-wide="true">
            <StatePanel icon="alert" tone="danger" title={t("error.title")} hint={t("error.hint")}>
              <Button icon="refresh" variant="primary">
                {t("action.retry")}
              </Button>
            </StatePanel>
            <p className="ds-caption">error</p>
          </div>
        </div>
      </Spec>

      <Spec
        title="Tooltip and key hint"
        note="A tooltip names an icon; it opens on hover and on keyboard focus."
      >
        <States
          items={[
            [
              "open",
              <div style={{ paddingTop: 32 }}>
                <Tooltip text={t("map.zoomIn")} open>
                  <IconButton icon="plus" label={t("map.zoomIn")} boxed />
                </Tooltip>
              </div>,
            ],
            [
              "on hover or focus",
              <div style={{ paddingTop: 32 }}>
                <Tooltip text={t("map.zoomOut")}>
                  <IconButton icon="minus" label={t("map.zoomOut")} boxed />
                </Tooltip>
              </div>,
            ],
            ["key hint", <kbd className="ui-kbd">Ctrl K</kbd>],
          ]}
        />
      </Spec>
    </Section>
  );
}
