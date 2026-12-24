import { act, fireEvent, render, screen, within } from "@testing-library/react";
import { useState } from "react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { I18nProvider } from "../i18n/I18nProvider";
import type { Lang } from "../i18n/translate";
import { Button, IconButton } from "./Button";
import { Stat } from "./Feedback";
import { FieldChip, SearchField, TextField } from "./Field";
import { Segmented } from "./Segmented";
import { ToastProvider, useToast } from "./ToastProvider";

describe("Button", () => {
  it("fires onClick, and not when disabled", () => {
    const onClick = vi.fn();
    const { rerender } = render(<Button onClick={onClick}>Go</Button>);
    fireEvent.click(screen.getByRole("button", { name: "Go" }));
    expect(onClick).toHaveBeenCalledTimes(1);

    rerender(
      <Button onClick={onClick} disabled>
        Go
      </Button>,
    );
    fireEvent.click(screen.getByRole("button", { name: "Go" }));
    expect(onClick).toHaveBeenCalledTimes(1);
  });

  it("ignores clicks while loading and says it is busy", () => {
    const onClick = vi.fn();
    render(
      <Button onClick={onClick} loading>
        Go
      </Button>,
    );
    const button = screen.getByRole("button", { name: "Go" });
    expect(button).toHaveAttribute("aria-busy", "true");
    fireEvent.click(button);
    expect(onClick).not.toHaveBeenCalled();
  });

  it("is a button of type button, so it never submits a form by accident", () => {
    render(<Button>Go</Button>);
    expect(screen.getByRole("button")).toHaveAttribute("type", "button");
  });
});

describe("IconButton", () => {
  it("is named by its label and reports a toggle's state", () => {
    render(<IconButton icon="moon" label="Dark theme" pressed />);
    expect(screen.getByRole("button", { name: "Dark theme" })).toHaveAttribute(
      "aria-pressed",
      "true",
    );
  });
});

describe("Segmented", () => {
  const options = [
    { value: "uz", text: "UZ" },
    { value: "ru", text: "RU" },
    { value: "en", text: "EN" },
  ] as const;

  function Harness({ start = "uz" }: { start?: Lang }) {
    const [value, setValue] = useState<Lang>(start);
    return <Segmented label="Language" options={options} value={value} onChange={setValue} />;
  }

  it("keeps only the chosen option in the tab order", () => {
    render(<Harness />);
    expect(screen.getByRole("radio", { name: "UZ" })).toHaveAttribute("tabindex", "0");
    expect(screen.getByRole("radio", { name: "RU" })).toHaveAttribute("tabindex", "-1");
  });

  it("moves and selects with the arrow keys, wrapping at both ends", () => {
    render(<Harness />);
    const group = screen.getByRole("radiogroup", { name: "Language" });
    fireEvent.keyDown(group, { key: "ArrowRight" });
    expect(screen.getByRole("radio", { name: "RU" })).toBeChecked();
    fireEvent.keyDown(group, { key: "ArrowLeft" });
    fireEvent.keyDown(group, { key: "ArrowLeft" });
    expect(screen.getByRole("radio", { name: "EN" })).toBeChecked();
    fireEvent.keyDown(group, { key: "ArrowRight" });
    expect(screen.getByRole("radio", { name: "UZ" })).toBeChecked();
  });

  it("jumps with Home and End and ignores other keys", () => {
    render(<Harness start="ru" />);
    const group = screen.getByRole("radiogroup");
    fireEvent.keyDown(group, { key: "End" });
    expect(screen.getByRole("radio", { name: "EN" })).toBeChecked();
    fireEvent.keyDown(group, { key: "Home" });
    expect(screen.getByRole("radio", { name: "UZ" })).toBeChecked();
    fireEvent.keyDown(group, { key: "a" });
    expect(screen.getByRole("radio", { name: "UZ" })).toBeChecked();
  });
});

describe("TextField", () => {
  it("links its error to the input, with words and not only a colour", () => {
    render(<TextField label="Weight" error="Enter a number" defaultValue="abc" />);
    const input = screen.getByLabelText("Weight");
    expect(input).toHaveAttribute("aria-invalid", "true");
    expect(input).toHaveAccessibleDescription("Enter a number");
  });
});

describe("SearchField", () => {
  const base = {
    label: "Search",
    placeholder: "…",
    clearLabel: "Clear",
    busyLabel: "Interpreting",
    onChange: vi.fn(),
    onSubmit: vi.fn(),
    onClear: vi.fn(),
  };

  afterEach(() => {
    vi.clearAllMocks();
  });

  it("submits on Enter, but not while the last sentence is still being interpreted", () => {
    const { rerender } = render(<SearchField {...base} value="Tashkent" />);
    fireEvent.submit(screen.getByRole("search"));
    expect(base.onSubmit).toHaveBeenCalledTimes(1);

    rerender(<SearchField {...base} value="Tashkent" status="interpreting" />);
    fireEvent.submit(screen.getByRole("search"));
    expect(base.onSubmit).toHaveBeenCalledTimes(1);
    expect(screen.getByRole("status")).toHaveTextContent("Interpreting");
  });

  it("offers a clear button only when something is typed", () => {
    const { rerender } = render(<SearchField {...base} value="" shortcut="Ctrl K" />);
    expect(screen.queryByRole("button", { name: "Clear" })).toBeNull();
    expect(screen.getByText("Ctrl K")).toBeInTheDocument();

    rerender(<SearchField {...base} value="Tashkent" shortcut="Ctrl K" />);
    fireEvent.click(screen.getByRole("button", { name: "Clear" }));
    expect(base.onClear).toHaveBeenCalledTimes(1);
    expect(screen.queryByText("Ctrl K")).toBeNull();
  });
});

describe("FieldChip", () => {
  it("names its remove button after the field and calls back", () => {
    const onRemove = vi.fn();
    render(
      <FieldChip label="Origin" value="Fergana" removeLabel="Remove: Origin" onRemove={onRemove} />,
    );
    fireEvent.click(screen.getByRole("button", { name: "Remove: Origin" }));
    expect(onRemove).toHaveBeenCalledTimes(1);
  });

  it("cannot be removed while disabled", () => {
    render(
      <FieldChip label="Origin" value="Fergana" removeLabel="Remove: Origin" state="disabled" />,
    );
    expect(screen.getByRole("button", { name: "Remove: Origin" })).toBeDisabled();
  });
});

describe("Stat", () => {
  it("reserves the width of its figure and shows a placeholder, not a zero, while loading", () => {
    const { container } = render(<Stat value={null} label="loads" digits={6} format={String} />);
    expect(container.querySelector("b")).toHaveStyle({ minWidth: "6ch" });
    expect(container.querySelector(".ui-skel")).not.toBeNull();
    expect(screen.queryByText("0")).toBeNull();
  });

  it("shows the formatted figure", () => {
    render(<Stat value={946} label="loads" format={(n) => `${String(n)}!`} />);
    expect(screen.getByText("946!")).toBeInTheDocument();
  });
});

describe("toasts", () => {
  function Trigger({ count }: { count: number }) {
    const toast = useToast();
    return (
      <button
        type="button"
        onClick={() => {
          for (let i = 1; i <= count; i++) toast({ message: `Message ${String(i)}` });
        }}
      >
        push
      </button>
    );
  }

  it("shows at most three at a time, the newest last, and each can be closed", () => {
    render(
      <I18nProvider initialLang="en" scoped>
        <ToastProvider>
          <Trigger count={5} />
        </ToastProvider>
      </I18nProvider>,
    );
    fireEvent.click(screen.getByRole("button", { name: "push" }));
    const shown = screen.getAllByRole("status");
    expect(shown).toHaveLength(3);
    const first = shown[0];
    const last = shown[2];
    if (!first || !last) throw new Error("expected three toasts");
    expect(within(last).getByText("Message 5")).toBeInTheDocument();
    fireEvent.click(within(first).getByRole("button", { name: "Close" }));
    expect(screen.getAllByRole("status")).toHaveLength(2);
  });

  it("goes away on its own after six seconds, but a danger toast stays", () => {
    vi.useFakeTimers();
    function Two() {
      const toast = useToast();
      return (
        <button
          type="button"
          onClick={() => {
            toast({ message: "Fine" });
            toast({ tone: "danger", message: "Broken" });
          }}
        >
          push
        </button>
      );
    }
    render(
      <I18nProvider initialLang="en" scoped>
        <ToastProvider>
          <Two />
        </ToastProvider>
      </I18nProvider>,
    );
    fireEvent.click(screen.getByRole("button", { name: "push" }));
    expect(screen.getByText("Fine")).toBeInTheDocument();
    act(() => {
      vi.advanceTimersByTime(6100);
    });
    expect(screen.queryByText("Fine")).toBeNull();
    expect(screen.getByText("Broken")).toBeInTheDocument();
    vi.useRealTimers();
  });
});
