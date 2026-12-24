import { fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { I18nProvider } from "../../i18n/I18nProvider";
import { BottomSheet, PEEK_PX, type Snap } from "./BottomSheet";

const SHEET_HEIGHT = 600;

beforeEach(() => {
  // jsdom lays nothing out: give the sheet a height and let ResizeObserver exist.
  Object.defineProperty(HTMLElement.prototype, "offsetHeight", {
    configurable: true,
    get: () => SHEET_HEIGHT,
  });
  vi.stubGlobal(
    "ResizeObserver",
    class {
      observe = vi.fn();
      unobserve = vi.fn();
      disconnect = vi.fn();
    },
  );
});

function renderSheet(
  snap: Snap,
  handlers: { onSnapChange?: (s: Snap) => void; onVisible?: (n: number) => void } = {},
) {
  return render(
    <I18nProvider initialLang="en" scoped>
      <BottomSheet
        snap={snap}
        onSnapChange={handlers.onSnapChange ?? (() => undefined)}
        onVisibleChange={handlers.onVisible ?? (() => undefined)}
        header={<h2>Loads</h2>}
      >
        <p>The list</p>
      </BottomSheet>
    </I18nProvider>,
  );
}

describe("BottomSheet", () => {
  it("shows its header always, and makes the body unreachable at the lowest point", () => {
    renderSheet(0);
    expect(screen.getByRole("heading", { name: "Loads" })).toBeInTheDocument();
    expect(screen.getByText("The list").parentElement).toHaveAttribute("inert");
    expect(screen.getByRole("button", { name: /expand|raise|open|show/i })).toHaveAttribute(
      "aria-expanded",
      "false",
    );
  });

  it("makes the body reachable from the half snap", () => {
    renderSheet(1);
    expect(screen.getByText("The list").parentElement).not.toHaveAttribute("inert");
  });

  it("tells the map how much of the sheet is on screen at each snap, and calms the full snap", () => {
    const onVisible = vi.fn();
    const { rerender } = renderSheet(0, { onVisible });
    expect(onVisible).toHaveBeenLastCalledWith(PEEK_PX);

    rerender(
      <I18nProvider initialLang="en" scoped>
        <BottomSheet snap={1} onSnapChange={() => undefined} onVisibleChange={onVisible} header="h">
          x
        </BottomSheet>
      </I18nProvider>,
    );
    expect(onVisible).toHaveBeenLastCalledWith(SHEET_HEIGHT - Math.round(SHEET_HEIGHT * 0.5));

    rerender(
      <I18nProvider initialLang="en" scoped>
        <BottomSheet snap={2} onSnapChange={() => undefined} onVisibleChange={onVisible} header="h">
          x
        </BottomSheet>
      </I18nProvider>,
    );
    // Full height hides the map anyway, so the inset stays what it was at half.
    expect(onVisible).toHaveBeenLastCalledWith(SHEET_HEIGHT - Math.round(SHEET_HEIGHT * 0.5));
  });

  it("steps with the arrow keys on the handle, and stops at the ends", () => {
    const onSnapChange = vi.fn();
    const { unmount } = renderSheet(1, { onSnapChange });
    const handle = screen.getByRole("button", { name: /.+/ });
    fireEvent.keyDown(handle, { key: "ArrowUp" });
    expect(onSnapChange).toHaveBeenLastCalledWith(2);
    fireEvent.keyDown(handle, { key: "ArrowDown" });
    expect(onSnapChange).toHaveBeenLastCalledWith(0);
    unmount();

    const atTop = vi.fn();
    renderSheet(2, { onSnapChange: atTop });
    fireEvent.keyDown(screen.getByRole("button", { name: /.+/ }), { key: "ArrowUp" });
    expect(atTop).not.toHaveBeenCalled();
  });

  it("steps up on a keyboard or screen-reader activation, and from the top back to the bottom", () => {
    const onSnapChange = vi.fn();
    const { unmount } = renderSheet(0, { onSnapChange });
    fireEvent.click(screen.getByRole("button", { name: /.+/ }), { detail: 0 });
    expect(onSnapChange).toHaveBeenLastCalledWith(1);
    unmount();

    const fromTop = vi.fn();
    renderSheet(2, { onSnapChange: fromTop });
    fireEvent.click(screen.getByRole("button", { name: /.+/ }), { detail: 0 });
    expect(fromTop).toHaveBeenLastCalledWith(0);
  });
});
