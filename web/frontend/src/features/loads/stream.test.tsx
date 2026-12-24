import { act, renderHook } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import {
  backoffDelay,
  CALM_MS,
  parseExpired,
  parseStreamLoad,
  useLoadStream,
  WATCHDOG_MS,
  type StreamHandlers,
} from "./stream";

class FakeEventSource {
  static instances: FakeEventSource[] = [];
  static readonly CONNECTING = 0;
  static readonly OPEN = 1;
  static readonly CLOSED = 2;
  readyState = 0;
  onopen: (() => void) | null = null;
  onerror: (() => void) | null = null;
  closed = false;
  private listeners = new Map<string, ((event: MessageEvent<string>) => void)[]>();

  readonly url: string;

  constructor(url: string) {
    this.url = url;
    FakeEventSource.instances.push(this);
  }
  addEventListener(type: string, listener: (event: MessageEvent<string>) => void) {
    this.listeners.set(type, [...(this.listeners.get(type) ?? []), listener]);
  }
  close() {
    this.closed = true;
    this.readyState = FakeEventSource.CLOSED;
  }
  open() {
    this.readyState = FakeEventSource.OPEN;
    this.onopen?.();
  }
  emit(type: string, data: unknown, id = "") {
    const event = { data: JSON.stringify(data), lastEventId: id } as MessageEvent<string>;
    this.listeners.get(type)?.forEach((listener) => {
      listener(event);
    });
  }
  fail(closed: boolean) {
    this.readyState = closed ? FakeEventSource.CLOSED : FakeEventSource.CONNECTING;
    this.onerror?.();
  }
}

const loadBody = {
  public_id: "6f1c2c1e-2b0a-4d2a-9a43-0d7c3a0c9a11",
  cargo_type: "cement",
  posted_at: "2026-12-24T09:00:00Z",
  status: "active",
  origin: { slug: "a" },
  destination: { slug: "b" },
};

describe("backoffDelay", () => {
  it("doubles up to 30 seconds and stays between half and the whole", () => {
    expect(backoffDelay(0, 0)).toBe(500);
    expect(backoffDelay(0, 1)).toBe(1000);
    expect(backoffDelay(3, 1)).toBe(8000);
    expect(backoffDelay(10, 1)).toBe(30_000);
    expect(backoffDelay(10, 0)).toBe(15_000);
  });
});

describe("parsing stream data", () => {
  it("accepts a well-formed load and rejects the rest", () => {
    expect(parseStreamLoad(JSON.stringify(loadBody))?.public_id).toBe(loadBody.public_id);
    expect(parseStreamLoad("not json")).toBeNull();
    expect(parseStreamLoad("null")).toBeNull();
    expect(parseStreamLoad(JSON.stringify({ ...loadBody, origin: null }))).toBeNull();
    expect(parseStreamLoad(JSON.stringify({ ...loadBody, public_id: 5 }))).toBeNull();
  });

  it("reads expired ids and ignores anything else", () => {
    expect(parseExpired('{"public_ids":["a","b",3]}')).toEqual(["a", "b"]);
    expect(parseExpired("{}")).toEqual([]);
    expect(parseExpired("oops")).toEqual([]);
  });
});

describe("useLoadStream", () => {
  let handlers: StreamHandlers;

  beforeEach(() => {
    vi.useFakeTimers();
    FakeEventSource.instances = [];
    vi.stubGlobal("EventSource", FakeEventSource);
    vi.spyOn(navigator, "onLine", "get").mockReturnValue(true);
    handlers = { onCreated: vi.fn(), onExpired: vi.fn(), onResync: vi.fn() };
  });
  afterEach(() => {
    vi.useRealTimers();
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
  });

  const current = () => {
    const source = FakeEventSource.instances.at(-1);
    if (!source) throw new Error("no connection yet");
    return source;
  };

  it("is live once the connection opens and passes events on", () => {
    const { result } = renderHook(() => useLoadStream(handlers));
    expect(result.current.state).toBe("reconnecting");
    act(() => {
      current().open();
    });
    expect(result.current.state).toBe("live");

    act(() => {
      current().emit("load.created", loadBody, "1-0");
      current().emit("load.expired", { public_ids: ["x"] }, "2-0");
      current().emit("stream.resync", {}, "3-0");
    });
    expect(handlers.onCreated).toHaveBeenCalledOnce();
    expect(handlers.onExpired).toHaveBeenCalledWith(["x"]);
    expect(handlers.onResync).toHaveBeenCalledOnce();
    expect(result.current.lastEventAt).not.toBeNull();
  });

  it("ignores a malformed load instead of crashing", () => {
    renderHook(() => useLoadStream(handlers));
    act(() => {
      current().open();
      current().emit("load.created", { public_id: 1 }, "1-0");
    });
    expect(handlers.onCreated).not.toHaveBeenCalled();
  });

  it("stays quiet about a short interruption, then says it is reconnecting", () => {
    const { result } = renderHook(() => useLoadStream(handlers));
    act(() => {
      current().open();
    });
    act(() => {
      current().fail(false);
    });
    expect(result.current.state).toBe("live");
    act(() => {
      vi.advanceTimersByTime(CALM_MS + 10);
    });
    expect(result.current.state).toBe("reconnecting");
  });

  it("goes back to live without alarm when the browser reconnects in time", () => {
    const { result } = renderHook(() => useLoadStream(handlers));
    act(() => {
      current().open();
      current().fail(false);
    });
    act(() => {
      vi.advanceTimersByTime(1000);
      current().open();
    });
    act(() => {
      vi.advanceTimersByTime(CALM_MS * 2);
    });
    expect(result.current.state).toBe("live");
    expect(handlers.onResync).not.toHaveBeenCalled();
  });

  it("retries with the last event id after a hard failure and asks for a resync after a long gap", () => {
    const { result } = renderHook(() => useLoadStream(handlers));
    act(() => {
      current().open();
      current().emit("load.created", loadBody, "17-0");
      current().fail(true);
    });
    const first = current();
    expect(first.closed).toBe(true);

    act(() => {
      vi.advanceTimersByTime(20_000);
    });
    const second = current();
    expect(second).not.toBe(first);
    expect(second.url).toContain("last_event_id=17-0");

    act(() => {
      second.open();
    });
    expect(result.current.state).toBe("live");
    expect(handlers.onResync).toHaveBeenCalledOnce();
  });

  it("treats a silent connection as dead", () => {
    renderHook(() => useLoadStream(handlers));
    act(() => {
      current().open();
    });
    const first = current();
    act(() => {
      vi.advanceTimersByTime(WATCHDOG_MS + 100);
    });
    expect(first.closed).toBe(true);
    act(() => {
      vi.advanceTimersByTime(40_000);
    });
    expect(current()).not.toBe(first);
  });

  it("a heartbeat keeps the connection alive", () => {
    renderHook(() => useLoadStream(handlers));
    act(() => {
      current().open();
    });
    const first = current();
    act(() => {
      vi.advanceTimersByTime(WATCHDOG_MS - 1000);
      first.emit("heartbeat", { time: "now" });
      vi.advanceTimersByTime(WATCHDOG_MS - 1000);
    });
    expect(first.closed).toBe(false);
  });

  it("shows offline when the network goes and reconnects when it returns", () => {
    const { result } = renderHook(() => useLoadStream(handlers));
    act(() => {
      current().open();
    });
    const first = current();
    act(() => {
      window.dispatchEvent(new Event("offline"));
    });
    expect(result.current.state).toBe("offline");
    expect(first.closed).toBe(true);

    act(() => {
      window.dispatchEvent(new Event("online"));
    });
    expect(current()).not.toBe(first);
  });

  it("closes the connection when the page unmounts", () => {
    const { unmount } = renderHook(() => useLoadStream(handlers));
    const source = current();
    unmount();
    expect(source.closed).toBe(true);
  });

  it("does not connect when disabled", () => {
    renderHook(() => useLoadStream(handlers, false));
    expect(FakeEventSource.instances).toHaveLength(0);
  });
});
