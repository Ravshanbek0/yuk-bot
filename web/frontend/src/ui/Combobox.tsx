import { useId, useRef, useState, type KeyboardEvent } from "react";

import { IconButton } from "./Button";
import { Icon } from "./Icon";

export interface ComboOption {
  value: string;
  text: string;
  /** Muted text after the name: the region, or the spelling that matched. */
  detail?: string | undefined;
}

interface ComboboxProps {
  label: string;
  placeholder?: string;
  /** The chosen option, if any. */
  value: ComboOption | null;
  /** Suggestions for what has been typed so far (the parent fetches them). */
  options: readonly ComboOption[];
  loading?: boolean;
  noResultsLabel: string;
  clearLabel: string;
  /** Called with what the person is typing; "" when the field is focused and empty. */
  onQueryChange: (query: string) => void;
  onSelect: (option: ComboOption | null) => void;
}

/**
 * A text field with a list of suggestions (the WAI-ARIA combobox pattern): focus stays in the
 * input, the arrow keys move a highlight through the list, Enter picks, Escape closes.
 */
export function Combobox({
  label,
  placeholder,
  value,
  options,
  loading = false,
  noResultsLabel,
  clearLabel,
  onQueryChange,
  onSelect,
}: ComboboxProps) {
  const id = useId();
  const listId = `${id}-list`;
  const input = useRef<HTMLInputElement>(null);
  const [draft, setDraft] = useState<string | null>(null);
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(0);

  const shown = draft ?? value?.text ?? "";
  const expanded = open && (options.length > 0 || (!loading && draft !== null && draft !== ""));
  const activeOption = options[Math.min(active, options.length - 1)];

  function choose(option: ComboOption | null) {
    setDraft(null);
    setOpen(false);
    setActive(0);
    onSelect(option);
  }

  function onKeyDown(event: KeyboardEvent<HTMLInputElement>) {
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      if (!open) {
        setOpen(true);
        return;
      }
      const step = event.key === "ArrowDown" ? 1 : -1;
      setActive((current) =>
        options.length === 0
          ? 0
          : (Math.min(current, options.length - 1) + step + options.length) % options.length,
      );
    } else if (event.key === "Enter" && expanded && activeOption) {
      event.preventDefault();
      choose(activeOption);
    } else if (event.key === "Escape" && (open || draft !== null)) {
      event.preventDefault();
      event.stopPropagation();
      setOpen(false);
      setDraft(null);
    }
  }

  return (
    <div className="ui-field ui-combo">
      <label className="ui-label" htmlFor={id}>
        {label}
      </label>
      <div className="ui-field__box">
        <input
          ref={input}
          id={id}
          role="combobox"
          aria-expanded={expanded}
          aria-controls={listId}
          aria-autocomplete="list"
          aria-activedescendant={
            expanded && activeOption ? `${id}-o-${activeOption.value}` : undefined
          }
          autoComplete="off"
          spellCheck={false}
          placeholder={placeholder}
          value={shown}
          onFocus={(event) => {
            setOpen(true);
            onQueryChange(draft ?? "");
            event.currentTarget.select();
          }}
          onBlur={() => {
            setOpen(false);
            setDraft(null);
          }}
          onChange={(event) => {
            setDraft(event.target.value);
            setOpen(true);
            setActive(0);
            onQueryChange(event.target.value);
          }}
          onKeyDown={onKeyDown}
        />
        {loading ? <Icon name="spinner" className="ui-spinner" /> : null}
        {value || draft ? (
          <IconButton
            icon="close"
            size="sm"
            label={clearLabel}
            // Keep focus in the input: a click on the button must not blur it first.
            onMouseDown={(event) => {
              event.preventDefault();
            }}
            onClick={() => {
              choose(null);
              input.current?.focus();
            }}
          />
        ) : (
          <Icon name="chevron" />
        )}
      </div>
      {open ? (
        <ul
          id={listId}
          className="ui-combo__list"
          role="listbox"
          aria-label={label}
          hidden={!expanded}
        >
          {options.map((option, index) => (
            <li
              key={option.value}
              id={`${id}-o-${option.value}`}
              role="option"
              aria-selected={index === active}
              data-active={index === active || undefined}
              onMouseDown={(event) => {
                event.preventDefault();
              }}
              onMouseMove={() => {
                setActive(index);
              }}
              onClick={() => {
                choose(option);
              }}
            >
              <span>{option.text}</span>
              {option.detail ? <span className="ui-combo__detail">{option.detail}</span> : null}
            </li>
          ))}
          {options.length === 0 && !loading ? (
            <li className="ui-combo__empty" role="presentation">
              {noResultsLabel}
            </li>
          ) : null}
        </ul>
      ) : null}
    </div>
  );
}
