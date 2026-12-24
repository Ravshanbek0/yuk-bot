import { fireEvent, render, screen } from "@testing-library/react";
import { useState } from "react";
import { describe, expect, it, vi } from "vitest";

import { must } from "../test/must";
import { Combobox, type ComboOption } from "./Combobox";

const OPTIONS: ComboOption[] = [
  { value: "samarkand", text: "Samarqand", detail: "Samarqand viloyati" },
  { value: "sam-town", text: "Samsonovka" },
  { value: "tashkent", text: "Toshkent" },
];

function Harness({
  options = OPTIONS,
  loading = false,
  onQueryChange = () => undefined,
  onSelect = () => undefined,
  initial = null,
}: {
  options?: ComboOption[];
  loading?: boolean;
  onQueryChange?: (query: string) => void;
  onSelect?: (option: ComboOption | null) => void;
  initial?: ComboOption | null;
}) {
  const [value, setValue] = useState<ComboOption | null>(initial);
  return (
    <Combobox
      label="From"
      placeholder="City"
      value={value}
      options={options}
      loading={loading}
      noResultsLabel="Nothing found"
      clearLabel="Clear"
      onQueryChange={onQueryChange}
      onSelect={(option) => {
        setValue(option);
        onSelect(option);
      }}
    />
  );
}

describe("Combobox", () => {
  it("is a labelled combobox that opens its list on focus and asks for suggestions", () => {
    const onQueryChange = vi.fn();
    render(<Harness onQueryChange={onQueryChange} />);
    const input = screen.getByRole("combobox", { name: "From" });
    expect(input).toHaveAttribute("aria-expanded", "false");

    fireEvent.focus(input);
    expect(input).toHaveAttribute("aria-expanded", "true");
    expect(onQueryChange).toHaveBeenLastCalledWith("");
    expect(screen.getAllByRole("option")).toHaveLength(3);
    expect(input).toHaveAttribute("aria-controls", screen.getByRole("listbox").id);
  });

  it("moves the highlight with the arrow keys, wrapping, and says which one is active", () => {
    render(<Harness />);
    const input = screen.getByRole("combobox");
    fireEvent.focus(input);

    const [first, second, third] = screen.getAllByRole("option");
    expect(input).toHaveAttribute("aria-activedescendant", first?.id);
    fireEvent.keyDown(input, { key: "ArrowDown" });
    expect(input).toHaveAttribute("aria-activedescendant", second?.id);
    expect(second).toHaveAttribute("aria-selected", "true");
    fireEvent.keyDown(input, { key: "ArrowUp" });
    fireEvent.keyDown(input, { key: "ArrowUp" });
    expect(input).toHaveAttribute("aria-activedescendant", third?.id);
  });

  it("picks the highlighted option with Enter and shows its name in the field", () => {
    const onSelect = vi.fn();
    render(<Harness onSelect={onSelect} />);
    const input = screen.getByRole("combobox");
    fireEvent.focus(input);
    fireEvent.keyDown(input, { key: "ArrowDown" });
    fireEvent.keyDown(input, { key: "Enter" });

    expect(onSelect).toHaveBeenCalledWith(OPTIONS[1]);
    expect(input).toHaveValue("Samsonovka");
    expect(input).toHaveAttribute("aria-expanded", "false");
  });

  it("picks with a click, and keeps what was typed in the field while typing", () => {
    const onSelect = vi.fn();
    const onQueryChange = vi.fn();
    render(<Harness onSelect={onSelect} onQueryChange={onQueryChange} />);
    const input = screen.getByRole("combobox");
    fireEvent.focus(input);
    fireEvent.change(input, { target: { value: "sam" } });
    expect(input).toHaveValue("sam");
    expect(onQueryChange).toHaveBeenLastCalledWith("sam");

    fireEvent.click(must(screen.getAllByRole("option")[0], "option"));
    expect(onSelect).toHaveBeenCalledWith(OPTIONS[0]);
    expect(input).toHaveValue("Samarqand");
  });

  it("closes on Escape and drops the half-typed text, without letting Escape reach a dialog", () => {
    const outer = vi.fn();
    render(
      <div onKeyDown={outer}>
        <Harness initial={OPTIONS[2] ?? null} />
      </div>,
    );
    const input = screen.getByRole("combobox");
    fireEvent.focus(input);
    fireEvent.change(input, { target: { value: "xyz" } });
    fireEvent.keyDown(input, { key: "Escape" });

    expect(input).toHaveValue("Toshkent");
    expect(input).toHaveAttribute("aria-expanded", "false");
    expect(outer).not.toHaveBeenCalled();
  });

  it("clears the choice with its button", () => {
    const onSelect = vi.fn();
    render(<Harness initial={OPTIONS[0] ?? null} onSelect={onSelect} />);
    fireEvent.click(screen.getByRole("button", { name: "Clear" }));
    expect(onSelect).toHaveBeenCalledWith(null);
    expect(screen.getByRole("combobox")).toHaveValue("");
  });

  it("says so when typed text matches nothing, and not while it is still loading", () => {
    const { rerender } = render(<Harness options={[]} />);
    const input = screen.getByRole("combobox");
    fireEvent.focus(input);
    fireEvent.change(input, { target: { value: "qqq" } });
    expect(screen.getByText("Nothing found")).toBeInTheDocument();

    rerender(<Harness options={[]} loading />);
    expect(screen.queryByText("Nothing found")).not.toBeInTheDocument();
  });
});
