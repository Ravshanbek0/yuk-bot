import { useRef, type KeyboardEvent } from "react";

interface SegmentedProps<T extends string> {
  label: string;
  options: readonly { value: T; text: string }[];
  value: T;
  onChange: (value: T) => void;
  /** Show hover on this option without a pointer (for /design). */
  forceHover?: T;
}

/**
 * A radio group drawn as a row of words (the language switch). Arrow keys move and select, Home
 * and End jump, and only the selected option is in the tab order, as a native radio group is.
 */
export function Segmented<T extends string>({
  label,
  options,
  value,
  onChange,
  forceHover,
}: SegmentedProps<T>) {
  const refs = useRef(new Map<T, HTMLButtonElement>());

  function onKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    const last = options.length - 1;
    const index = options.findIndex((option) => option.value === value);
    const moves: Record<string, number> = {
      ArrowRight: index === last ? 0 : index + 1,
      ArrowDown: index === last ? 0 : index + 1,
      ArrowLeft: index === 0 ? last : index - 1,
      ArrowUp: index === 0 ? last : index - 1,
      Home: 0,
      End: last,
    };
    const next = moves[event.key];
    if (next === undefined) return;
    event.preventDefault();
    const option = options[next];
    if (!option) return;
    onChange(option.value);
    refs.current.get(option.value)?.focus();
  }

  return (
    <div className="ui-seg" role="radiogroup" aria-label={label} onKeyDown={onKeyDown}>
      {options.map((option) => {
        const selected = option.value === value;
        return (
          <button
            key={option.value}
            ref={(node) => {
              if (node) refs.current.set(option.value, node);
              else refs.current.delete(option.value);
            }}
            type="button"
            role="radio"
            aria-checked={selected}
            tabIndex={selected ? 0 : -1}
            data-force={forceHover === option.value ? "hover" : undefined}
            onClick={() => {
              onChange(option.value);
            }}
          >
            {option.text}
          </button>
        );
      })}
    </div>
  );
}
