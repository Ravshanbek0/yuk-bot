import { useEffect, useRef, useState, type ReactNode } from "react";

import { IconButton } from "./Button";
import { Icon, type IconName } from "./Icon";

// ── stamp ────────────────────────────────────────────────────────────────

interface StampProps {
  children: ReactNode;
  tone?: "stamp" | "ok" | "warn" | "danger" | "ink";
  size?: "sm" | "md";
  /** A slight tilt, as if it were pressed by hand. Used once per card at most. */
  tilt?: boolean;
}

export function Stamp({ children, tone = "stamp", size = "md", tilt = false }: StampProps) {
  return (
    <span className="ui-stamp" data-tone={tone} data-size={size} data-tilt={tilt || undefined}>
      {children}
    </span>
  );
}

/** The word NEW on a card that has just arrived. */
export function FreshTag({ children }: { children: ReactNode }) {
  return <span className="ui-fresh">{children}</span>;
}

// ── connection status ────────────────────────────────────────────────────

export type ConnectionState = "live" | "reconnecting" | "offline";

interface ConnectionStatusProps {
  state: ConnectionState;
  labels: Record<ConnectionState, string>;
  /** Shown after the label, for example "Last update 15:51". */
  detail?: string;
}

export function ConnectionStatus({ state, labels, detail }: ConnectionStatusProps) {
  return (
    <span className="ui-conn" data-state={state} role="status">
      {state === "live" ? <i className="ui-conn__dot" aria-hidden="true" /> : null}
      {state === "reconnecting" ? <Icon name="spinner" className="ui-spinner" /> : null}
      {state === "offline" ? <Icon name="offline" /> : null}
      <span>{labels[state]}</span>
      {detail ? <span className="ui-conn__detail">· {detail}</span> : null}
    </span>
  );
}

// ── banner ───────────────────────────────────────────────────────────────

const toneIcon: Record<"info" | "ok" | "warn" | "danger", IconName> = {
  info: "info",
  ok: "check",
  warn: "alert",
  danger: "alert",
};

interface BannerProps {
  tone?: "info" | "ok" | "warn" | "danger";
  title?: string;
  children: ReactNode;
  action?: ReactNode;
}

export function Banner({ tone = "info", title, children, action }: BannerProps) {
  return (
    <div className="ui-banner" data-tone={tone} role={tone === "danger" ? "alert" : "status"}>
      <Icon name={toneIcon[tone]} size={20} />
      <div className="ui-banner__body">
        {title ? <p className="ui-banner__title">{title}</p> : null}
        <p className="ui-banner__text">{children}</p>
      </div>
      {action ? <div className="ui-banner__action">{action}</div> : null}
    </div>
  );
}

// ── toast ────────────────────────────────────────────────────────────────

export type ToastTone = "info" | "live" | "ok" | "danger";

interface ToastProps {
  tone?: ToastTone;
  title?: string;
  children: ReactNode;
  action?: ReactNode;
  closeLabel: string;
  onClose?: () => void;
}

export function Toast({ tone = "info", title, children, action, closeLabel, onClose }: ToastProps) {
  const icon: IconName =
    tone === "ok" ? "check" : tone === "danger" ? "alert" : tone === "live" ? "route" : "info";
  return (
    <div className="ui-toast" data-tone={tone} role={tone === "danger" ? "alert" : "status"}>
      <Icon name={icon} size={20} />
      <div className="ui-toast__body">
        {title ? <p className="ui-toast__title">{title}</p> : null}
        <p>{children}</p>
      </div>
      <div className="ui-toast__actions">
        {action}
        {onClose ? <IconButton icon="close" label={closeLabel} onClick={onClose} /> : null}
      </div>
    </div>
  );
}

// ── skeleton ─────────────────────────────────────────────────────────────

export function Skeleton({ width, size }: { width: string; size?: "lg" }) {
  return <span className="ui-skel" data-size={size} style={{ width }} aria-hidden="true" />;
}

// ── tooltip ──────────────────────────────────────────────────────────────

interface TooltipProps {
  text: string;
  children: ReactNode;
  /** Keep it open (for /design). */
  open?: boolean;
}

export function Tooltip({ text, children, open }: TooltipProps) {
  return (
    <span className="ui-tipwrap">
      {children}
      <span role="tooltip" className="ui-tip" data-open={open ? "true" : undefined}>
        {text}
      </span>
    </span>
  );
}

// ── stat ─────────────────────────────────────────────────────────────────

interface StatProps {
  /** `null` while loading: a bar of the same width stands in, so nothing moves when it arrives. */
  value: number | null;
  label: string;
  /** Characters reserved for the figure, so a growing number never pushes its neighbours. */
  digits?: number;
  format: (value: number) => string;
}

export function Stat({ value, label, digits = 5, format }: StatProps) {
  const [tick, setTick] = useState(false);
  const previous = useRef(value);
  useEffect(() => {
    if (previous.current !== null && value !== null && previous.current !== value) {
      // A changed figure dims for an instant and returns, so the eye catches the update.
      const start = window.setTimeout(() => {
        setTick(true);
      }, 0);
      const stop = window.setTimeout(() => {
        setTick(false);
      }, 240);
      previous.current = value;
      return () => {
        window.clearTimeout(start);
        window.clearTimeout(stop);
      };
    }
    previous.current = value;
    return undefined;
  }, [value]);

  return (
    <span className="ui-stat">
      <b style={{ minWidth: `${String(digits)}ch` }} data-tick={tick || undefined}>
        {value === null ? <Skeleton width={`${String(digits - 1)}ch`} size="lg" /> : format(value)}
      </b>
      <span>{label}</span>
    </span>
  );
}

// ── state panel (empty, error) ───────────────────────────────────────────

interface StatePanelProps {
  icon: IconName;
  title: string;
  hint?: string;
  tone?: "neutral" | "danger";
  children?: ReactNode;
}

export function StatePanel({ icon, title, hint, tone = "neutral", children }: StatePanelProps) {
  return (
    <section className="ui-state" data-tone={tone} role={tone === "danger" ? "alert" : undefined}>
      <Icon name={icon} size={24} />
      <h3 className="ui-state__title">{title}</h3>
      {hint ? <p className="ui-state__hint">{hint}</p> : null}
      {children ? <div className="ui-state__actions">{children}</div> : null}
    </section>
  );
}
