// The live stream of loads (Server-Sent Events) and the quiet status that goes with it.
//
// The server ends every connection after 15 minutes and sends a heartbeat every 15 seconds. A
// browser reconnects on its own and sends `Last-Event-ID`; this hook adds what the browser does
// not do: back off when the server answers with an error, notice a stalled connection, follow
// the network going away and coming back, and ask the page to reload what was missed.

import { useEffect, useRef, useState } from "react";

import { apiUrl } from "../../lib/api/base";
import type { Load } from "../../lib/domain";
import type { ConnectionState } from "../../ui/Feedback";

export interface StreamHandlers {
  onCreated: (load: Load) => void;
  onExpired: (publicIds: string[]) => void;
  /** Events may have been missed: reload what is on screen. */
  onResync: () => void;
}

export const STREAM_PATH = "/api/v1/loads/stream";
/** A connection problem that clears within this time is never shown: the server ends streams on purpose. */
export const CALM_MS = 2500;
/** Three heartbeats of silence mean the connection is dead even if the browser has not noticed. */
export const WATCHDOG_MS = 45_000;
/** Being away longer than this means the server's replay buffer may not cover the gap. */
const RESYNC_AFTER_MS = 10_000;

/** Wait between attempts: doubles up to 30 s, spread between half and the whole to avoid a stampede. */
export function backoffDelay(attempt: number, random = Math.random()): number {
  const ceiling = Math.min(30_000, 1000 * 2 ** attempt);
  return ceiling / 2 + random * (ceiling / 2);
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

/** The data of a stream event is untrusted: check the parts the page relies on. */
export function parseStreamLoad(data: string): Load | null {
  try {
    const value: unknown = JSON.parse(data);
    if (!isRecord(value)) return null;
    const { origin, destination } = value;
    if (
      typeof value.public_id !== "string" ||
      typeof value.cargo_type !== "string" ||
      typeof value.posted_at !== "string" ||
      typeof value.status !== "string" ||
      !isRecord(origin) ||
      typeof origin.slug !== "string" ||
      !isRecord(destination) ||
      typeof destination.slug !== "string"
    ) {
      return null;
    }
    return value as unknown as Load;
  } catch {
    return null;
  }
}

export function parseExpired(data: string): string[] {
  try {
    const value: unknown = JSON.parse(data);
    if (!isRecord(value) || !Array.isArray(value.public_ids)) return [];
    return value.public_ids.filter((id): id is string => typeof id === "string");
  } catch {
    return [];
  }
}

export function useLoadStream(
  handlers: StreamHandlers,
  enabled = true,
): { state: ConnectionState; lastEventAt: Date | null } {
  const [state, setState] = useState<ConnectionState>("reconnecting");
  const [lastEventAt, setLastEventAt] = useState<Date | null>(null);
  const latest = useRef(handlers);
  useEffect(() => {
    latest.current = handlers;
  });

  useEffect(() => {
    if (!enabled || typeof EventSource === "undefined") return undefined;

    let source: EventSource | null = null;
    let lastId: string | null = null;
    let attempt = 0;
    let retryTimer: number | undefined;
    let calmTimer: number | undefined;
    let watchdog: number | undefined;
    let downSince: number | null = null;
    let disposed = false;

    const stopTimers = () => {
      window.clearTimeout(retryTimer);
      window.clearTimeout(calmTimer);
      window.clearTimeout(watchdog);
      calmTimer = undefined;
    };

    const showDown = () => {
      downSince ??= Date.now();
      calmTimer ??= window.setTimeout(() => {
        setState(navigator.onLine ? "reconnecting" : "offline");
      }, CALM_MS);
    };

    const armWatchdog = () => {
      window.clearTimeout(watchdog);
      watchdog = window.setTimeout(fail, WATCHDOG_MS);
    };

    function fail() {
      source?.close();
      source = null;
      window.clearTimeout(watchdog);
      showDown();
      window.clearTimeout(retryTimer);
      retryTimer = window.setTimeout(connect, backoffDelay(attempt));
      attempt += 1;
    }

    function connect() {
      if (disposed) return;
      const query = lastId
        ? `?format=sse&last_event_id=${encodeURIComponent(lastId)}`
        : "?format=sse";
      const next = new EventSource(apiUrl(`${STREAM_PATH}${query}`));
      source = next;

      next.onopen = () => {
        attempt = 0;
        window.clearTimeout(calmTimer);
        calmTimer = undefined;
        setState("live");
        if (downSince !== null && Date.now() - downSince > RESYNC_AFTER_MS)
          latest.current.onResync();
        downSince = null;
        armWatchdog();
      };
      next.onerror = () => {
        // CLOSED: the browser gave up (the server answered with an error), so we retry with
        // backoff. CONNECTING: the browser is already retrying by itself.
        if (next.readyState === EventSource.CLOSED) fail();
        else showDown();
      };

      const seen = (event: MessageEvent) => {
        if (event.lastEventId) lastId = event.lastEventId;
        setLastEventAt(new Date());
        armWatchdog();
      };
      next.addEventListener("load.created", (event: MessageEvent<string>) => {
        seen(event);
        const load = parseStreamLoad(event.data);
        if (load) latest.current.onCreated(load);
      });
      next.addEventListener("load.expired", (event: MessageEvent<string>) => {
        seen(event);
        const ids = parseExpired(event.data);
        if (ids.length) latest.current.onExpired(ids);
      });
      next.addEventListener("stream.resync", (event: MessageEvent<string>) => {
        seen(event);
        latest.current.onResync();
      });
      next.addEventListener("heartbeat", (event: MessageEvent<string>) => {
        seen(event);
      });
    }

    const goOffline = () => {
      stopTimers();
      source?.close();
      source = null;
      downSince ??= Date.now();
      setState("offline");
    };
    const goOnline = () => {
      stopTimers();
      source?.close();
      attempt = 0;
      connect();
    };

    window.addEventListener("offline", goOffline);
    window.addEventListener("online", goOnline);
    if (navigator.onLine) connect();
    else goOffline();

    return () => {
      disposed = true;
      stopTimers();
      source?.close();
      window.removeEventListener("offline", goOffline);
      window.removeEventListener("online", goOnline);
    };
  }, [enabled]);

  return { state, lastEventAt };
}
