import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { Dialog } from "./Dialog";

describe("Dialog", () => {
  it("is closed and empty until opened, then holds its content and is named", () => {
    const { rerender } = render(
      <Dialog open={false} onClose={() => undefined} label="Filters">
        <button type="button">Apply</button>
      </Dialog>,
    );
    expect(screen.queryByRole("button", { name: "Apply" })).not.toBeInTheDocument();

    rerender(
      <Dialog open onClose={() => undefined} label="Filters">
        <button type="button">Apply</button>
      </Dialog>,
    );
    expect(screen.getByRole("dialog", { name: "Filters" })).toHaveAttribute("open");
    expect(screen.getByRole("button", { name: "Apply" })).toBeInTheDocument();
  });

  it("closes the native dialog when `open` turns false; the close event reaches onClose once", () => {
    const onClose = vi.fn();
    const { rerender } = render(
      <Dialog open onClose={onClose} label="Filters">
        x
      </Dialog>,
    );
    rerender(
      <Dialog open={false} onClose={onClose} label="Filters">
        x
      </Dialog>,
    );
    expect(document.querySelector("dialog")).not.toHaveAttribute("open");
    // The browser fires `close` for our own close() as well, so callers' onClose must be a plain
    // "set the state to closed", which is safe to run when it already is.
    expect(onClose).toHaveBeenCalledTimes(1);
  });

  it("asks to close when the browser closes it (Escape) and on a backdrop click", () => {
    const onClose = vi.fn();
    render(
      <Dialog open onClose={onClose} label="Filters">
        <p>Body</p>
      </Dialog>,
    );
    const dialog = screen.getByRole("dialog");

    fireEvent.click(screen.getByText("Body"));
    expect(onClose).not.toHaveBeenCalled();

    fireEvent.click(dialog);
    expect(onClose).toHaveBeenCalledTimes(1);

    fireEvent(dialog, new Event("close"));
    expect(onClose).toHaveBeenCalledTimes(2);
  });
});
