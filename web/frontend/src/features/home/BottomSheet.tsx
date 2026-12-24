import {
  useCallback,
  useEffect,
  useLayoutEffect,
  useRef,
  useState,
  type KeyboardEvent,
  type PointerEvent,
  type ReactNode,
} from "react";

import { useI18n } from "../../i18n/I18nProvider";
import { Icon } from "../../ui/Icon";

/** 0 = peek (a header strip), 1 = half the screen, 2 = full. */
export type Snap = 0 | 1 | 2;

/** The height of the strip that stays visible at the lowest snap point. */
export const PEEK_PX = 96;

interface BottomSheetProps {
  snap: Snap;
  onSnapChange: (snap: Snap) => void;
  /** How much of the sheet is on screen, in pixels, so the map can keep its selection clear of it. */
  onVisibleChange: (pixels: number) => void;
  /** Always visible, even at the lowest snap point. */
  header: ReactNode;
  /** The part that scrolls; unreachable (inert) while the sheet is at its lowest point. */
  children: ReactNode;
}

/**
 * The panel that holds the list on a phone. It rests at three heights; a drag on the handle moves
 * it and it settles on the nearest one, a tap or the arrow keys step between them. Only
 * `transform` changes, so moving it never lays the page out again.
 */
export function BottomSheet({
  snap,
  onSnapChange,
  onVisibleChange,
  header,
  children,
}: BottomSheetProps) {
  const { t } = useI18n();
  const sheet = useRef<HTMLElement>(null);
  const drag = useRef<{ startY: number; startOffset: number; time: number; moved: boolean } | null>(
    null,
  );
  const [height, setHeight] = useState(0);

  const offsets = useCallback(
    (): [number, number, number] => [Math.max(0, height - PEEK_PX), Math.round(height * 0.5), 0],
    [height],
  );
  const offsetFor = (value: Snap) => offsets()[value];

  // Measure the sheet; it follows the height of its container.
  useLayoutEffect(() => {
    const element = sheet.current;
    if (!element) return undefined;
    const measure = () => {
      setHeight(element.offsetHeight);
    };
    measure();
    const observer = new ResizeObserver(measure);
    observer.observe(element);
    return () => {
      observer.disconnect();
    };
  }, []);

  useEffect(() => {
    if (height === 0) return;
    // At full height the map is hidden anyway; keep the half-height inset so closing it later is calm.
    onVisibleChange(height - offsetFor(snap === 2 ? 1 : snap));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [snap, height]);

  function setOffset(pixels: number | null) {
    const element = sheet.current;
    if (!element) return;
    if (pixels === null) {
      element.style.removeProperty("transform");
      element.removeAttribute("data-dragging");
    } else {
      element.style.transform = `translateY(${String(pixels)}px)`;
      element.setAttribute("data-dragging", "true");
    }
  }

  function onPointerDown(event: PointerEvent<HTMLDivElement>) {
    if (event.pointerType === "mouse" && event.button !== 0) return;
    event.currentTarget.setPointerCapture(event.pointerId);
    drag.current = {
      startY: event.clientY,
      startOffset: offsetFor(snap),
      time: event.timeStamp,
      moved: false,
    };
  }

  function onPointerMove(event: PointerEvent<HTMLDivElement>) {
    const state = drag.current;
    if (!state) return;
    const delta = event.clientY - state.startY;
    if (Math.abs(delta) > 4) state.moved = true;
    if (!state.moved) return;
    const [low] = offsets();
    setOffset(Math.min(low, Math.max(0, state.startOffset + delta)));
  }

  function onPointerEnd(event: PointerEvent<HTMLDivElement>) {
    const state = drag.current;
    drag.current = null;
    if (!state) return;
    if (!state.moved) {
      // A tap steps up, or back to the bottom from the top.
      setOffset(null);
      onSnapChange(snap === 2 ? 0 : ((snap + 1) as Snap));
      return;
    }
    const delta = event.clientY - state.startY;
    const speed = delta / Math.max(1, event.timeStamp - state.time); // px per ms, down is positive
    const projected = state.startOffset + delta + speed * 120;
    const candidates: Snap[] = [0, 1, 2];
    const nearest = candidates.reduce((best, value) =>
      Math.abs(offsetFor(value) - projected) < Math.abs(offsetFor(best) - projected) ? value : best,
    );
    setOffset(null);
    onSnapChange(nearest);
  }

  function onKeyDown(event: KeyboardEvent<HTMLButtonElement>) {
    if (event.key === "ArrowUp" && snap < 2) {
      event.preventDefault();
      onSnapChange((snap + 1) as Snap);
    } else if (event.key === "ArrowDown" && snap > 0) {
      event.preventDefault();
      onSnapChange((snap - 1) as Snap);
    }
  }

  return (
    <section
      ref={sheet}
      className="sheet"
      data-snap={snap}
      aria-label={t("sheet.label")}
      style={height ? { ["--sheet-offset" as string]: `${String(offsetFor(snap))}px` } : undefined}
    >
      <div
        className="sheet__grab"
        onPointerDown={onPointerDown}
        onPointerMove={onPointerMove}
        onPointerUp={onPointerEnd}
        onPointerCancel={onPointerEnd}
      >
        <button
          type="button"
          className="sheet__handle"
          aria-label={snap === 2 ? t("sheet.collapse") : t("sheet.expand")}
          aria-expanded={snap > 0}
          onKeyDown={onKeyDown}
          onClick={(event) => {
            // Pointer taps are handled by the drag logic; this is the keyboard and screen reader path.
            if (event.detail === 0) onSnapChange(snap === 2 ? 0 : ((snap + 1) as Snap));
          }}
        >
          <span aria-hidden="true" />
          <Icon name={snap === 2 ? "chevron" : "up"} size={16} />
        </button>
      </div>
      <div className="sheet__header">{header}</div>
      <div className="sheet__body" inert={snap === 0}>
        {children}
      </div>
    </section>
  );
}
