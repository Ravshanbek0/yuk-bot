import { useEffect, useRef, useState, type KeyboardEvent, type RefObject } from "react";

import { useI18n } from "../../i18n/I18nProvider";
import { errorKind } from "../../lib/api/errors";
import type { Load } from "../../lib/domain";
import { prefersReducedMotion } from "../../lib/motion";
import { Button } from "../../ui/Button";
import { Banner, StatePanel } from "../../ui/Feedback";
import { LoadCard, LoadSkeleton } from "../loads/LoadCard";
import type { FilterGroup } from "../loads/filters";
import { useFlip } from "./useFlip";
import type { InsertGate } from "./useLiveLoads";

export interface RelaxOption {
  group: FilterGroup;
  label: string;
  value: string;
}

export type LinkedLoad =
  { state: "loading" } | { state: "missing" } | { state: "found"; load: Load };

interface LoadListProps {
  loads: readonly Load[];
  status: "pending" | "error" | "success";
  error: unknown;
  hasNextPage: boolean;
  isFetchingNextPage: boolean;
  onLoadMore: () => void;
  selectedId: string | undefined;
  /** The open load when it is not among `loads` (a shared link to an older one). */
  linked: LinkedLoad | undefined;
  freshIds: readonly string[];
  /** Loads that arrived while the reader was busy, waiting behind the button. */
  pending: number;
  onFlush: () => void;
  now: Date;
  gate: RefObject<InsertGate>;
  filtersActive: boolean;
  relax: readonly RelaxOption[];
  offline: boolean;
  onRelax: (group: FilterGroup) => void;
  onClearFilters: () => void;
  onRetry: () => void;
  onSelect: (id: string | null) => void;
  onActive: (id: string | null) => void;
  onContact: (id: string) => void;
  onCloseLinked: () => void;
}

/** The loads as an option list: the complete alternative to the map for keyboard and screen readers. */
export function LoadList(props: LoadListProps) {
  const { t } = useI18n();
  const {
    loads,
    status,
    selectedId,
    freshIds,
    pending,
    now,
    gate,
    onSelect,
    onActive,
    onContact,
    onLoadMore,
  } = props;
  const scroller = useRef<HTMLDivElement>(null);
  const listbox = useRef<HTMLDivElement>(null);
  const sentinel = useRef<HTMLDivElement>(null);
  const [tabbable, setTabbable] = useState<string | undefined>(undefined);

  useFlip(
    listbox,
    loads.map((load) => load.public_id),
  );

  // Tell the live feed whether a new card can slide in without disturbing the reader.
  function updateGate(partial: Partial<InsertGate>) {
    Object.assign(gate.current, partial);
  }
  function onScroll() {
    updateGate({ atTop: (scroller.current?.scrollTop ?? 0) < 4 });
  }

  // A selection made on the map brings its card into view.
  useEffect(() => {
    if (!selectedId) return;
    const card = listbox.current?.querySelector<HTMLElement>(`[data-load="${selectedId}"]`);
    card?.scrollIntoView({
      block: "nearest",
      behavior: prefersReducedMotion() ? "auto" : "smooth",
    });
  }, [selectedId, loads.length]);

  // More loads are fetched when the end of the list comes into view.
  useEffect(() => {
    const end = sentinel.current;
    const root = scroller.current;
    if (!end || !root || !props.hasNextPage || typeof IntersectionObserver === "undefined") {
      return undefined;
    }
    const observer = new IntersectionObserver(
      (entries) => {
        if (entries.some((entry) => entry.isIntersecting) && !props.isFetchingNextPage) {
          onLoadMore();
        }
      },
      { root, rootMargin: "240px" },
    );
    observer.observe(end);
    return () => {
      observer.disconnect();
    };
  }, [props.hasNextPage, props.isFetchingNextPage, onLoadMore, loads.length]);

  const tabbableId =
    tabbable && loads.some((load) => load.public_id === tabbable)
      ? tabbable
      : selectedId && loads.some((load) => load.public_id === selectedId)
        ? selectedId
        : loads[0]?.public_id;

  function onKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    const keys = ["ArrowDown", "ArrowUp", "Home", "End", "Escape"];
    if (!keys.includes(event.key)) return;
    const cards = Array.from(listbox.current?.querySelectorAll<HTMLElement>("[role=option]") ?? []);
    const index = cards.findIndex((card) => card === document.activeElement);
    if (event.key === "Escape") {
      if (selectedId) {
        event.preventDefault();
        onSelect(null);
      }
      return;
    }
    if (index === -1) return;
    event.preventDefault();
    const target =
      event.key === "Home"
        ? 0
        : event.key === "End"
          ? cards.length - 1
          : Math.min(cards.length - 1, Math.max(0, index + (event.key === "ArrowDown" ? 1 : -1)));
    cards[target]?.focus();
  }

  const body = (() => {
    if (status === "pending") {
      return (
        <div className="ll__list" aria-busy="true">
          {[0, 1, 2, 3, 4].map((i) => (
            <LoadSkeleton key={i} />
          ))}
        </div>
      );
    }
    if (status === "error") {
      const kind = errorKind(props.error);
      return (
        <StatePanel
          icon={props.offline ? "offline" : "alert"}
          tone="danger"
          title={t("error.title")}
          hint={
            props.offline
              ? t("offline.banner")
              : kind === "rateLimited"
                ? t("error.rateLimited")
                : t("error.hint")
          }
        >
          <Button icon="refresh" onClick={props.onRetry}>
            {t("action.retry")}
          </Button>
        </StatePanel>
      );
    }
    if (loads.length === 0 && props.linked?.state !== "found") {
      return props.filtersActive ? (
        <StatePanel icon="search" title={t("empty.search.title")} hint={t("empty.search.hint")}>
          {props.relax.length > 0 ? (
            <div className="ll__relax">
              <span className="ui-label">{t("empty.search.relax")}</span>
              <div className="ll__relax-row">
                {props.relax.map((option) => (
                  <Button
                    key={option.group}
                    size="sm"
                    icon="close"
                    onClick={() => {
                      props.onRelax(option.group);
                    }}
                  >
                    {`${option.label}: ${option.value}`}
                  </Button>
                ))}
              </div>
            </div>
          ) : null}
          <Button variant="ghost" size="sm" onClick={props.onClearFilters}>
            {t("action.clearFilters")}
          </Button>
        </StatePanel>
      ) : (
        <StatePanel icon="truck" title={t("empty.list.title")} hint={t("empty.list.hint")} />
      );
    }
    return (
      <div
        ref={listbox}
        className="ll__list"
        role="listbox"
        aria-label={t("list.title")}
        aria-multiselectable="false"
        onKeyDown={onKeyDown}
      >
        {props.linked?.state === "found" ? (
          <div className="ll__linked">
            <span className="ui-label">{t("list.linked")}</span>
            <LoadCard
              load={props.linked.load}
              selected
              now={now}
              tabIndex={0}
              onSelect={() => {
                onSelect(null);
              }}
              onActive={onActive}
              onContact={onContact}
            />
          </div>
        ) : null}
        {loads.map((load) => (
          <LoadCard
            key={load.public_id}
            load={load}
            selected={load.public_id === selectedId}
            fresh={freshIds.includes(load.public_id)}
            now={now}
            tabIndex={load.public_id === tabbableId ? 0 : -1}
            onSelect={(id) => {
              onSelect(id === selectedId ? null : id);
            }}
            onActive={(id) => {
              if (id) setTabbable(id);
              onActive(id);
            }}
            onContact={onContact}
          />
        ))}
        {props.hasNextPage ? (
          <div ref={sentinel} className="ll__more">
            <Button variant="secondary" loading={props.isFetchingNextPage} onClick={onLoadMore}>
              {t("list.loadMore")}
            </Button>
          </div>
        ) : null}
      </div>
    );
  })();

  return (
    <div className="ll-wrap">
      <div
        ref={scroller}
        className="ll"
        onScroll={onScroll}
        onPointerEnter={() => {
          updateGate({ busy: true });
        }}
        onPointerLeave={() => {
          updateGate({ busy: false });
        }}
        onFocus={() => {
          updateGate({ busy: true });
        }}
        onBlur={(event) => {
          if (!event.currentTarget.contains(event.relatedTarget)) updateGate({ busy: false });
        }}
      >
        {props.linked?.state === "missing" ? (
          <Banner
            tone="warn"
            action={
              <Button size="sm" variant="ghost" onClick={props.onCloseLinked}>
                {t("action.close")}
              </Button>
            }
          >
            {t("list.linkedMissing")}
          </Banner>
        ) : null}
        {body}
      </div>
      {pending > 0 ? (
        <div className="ll__pill">
          <Button
            variant="primary"
            size="sm"
            icon="up"
            onClick={() => {
              props.onFlush();
              scroller.current?.scrollTo({ top: 0 });
            }}
          >
            {t("list.showNew", { count: pending })}
          </Button>
        </div>
      ) : null}
    </div>
  );
}
