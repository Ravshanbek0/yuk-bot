import {
  useId,
  type ChangeEvent,
  type InputHTMLAttributes,
  type ReactNode,
  type SelectHTMLAttributes,
} from "react";

import type { ForceState } from "./Button";
import { Icon } from "./Icon";
import { IconButton } from "./Button";

// ── text field ───────────────────────────────────────────────────────────

interface TextFieldProps extends Omit<InputHTMLAttributes<HTMLInputElement>, "size"> {
  label: string;
  hint?: string;
  /** An error message. Setting it marks the field invalid; it has an icon, not just a colour. */
  error?: string;
  /** A unit shown after the value, such as "t". */
  unit?: string;
  force?: ForceState;
}

export function TextField({
  label,
  hint,
  error,
  unit,
  force,
  id,
  disabled,
  readOnly,
  ...rest
}: TextFieldProps) {
  const auto = useId();
  const inputId = id ?? auto;
  const noteId = `${inputId}-note`;
  const note = error ?? hint;
  return (
    <div className="ui-field">
      <label className="ui-label" htmlFor={inputId}>
        {label}
      </label>
      <div
        className="ui-field__box"
        data-invalid={error ? "true" : undefined}
        data-disabled={disabled ? "true" : undefined}
        data-readonly={readOnly ? "true" : undefined}
        data-force={force}
      >
        <input
          {...rest}
          id={inputId}
          disabled={disabled}
          readOnly={readOnly}
          aria-invalid={error ? true : undefined}
          aria-describedby={note ? noteId : undefined}
        />
        {unit ? <span className="ui-field__unit">{unit}</span> : null}
      </div>
      {note ? (
        <p id={noteId} className="ui-field__note" data-tone={error ? "danger" : undefined}>
          {error ? <Icon name="alert" size={16} /> : null}
          <span>{note}</span>
        </p>
      ) : null}
    </div>
  );
}

// ── search field ─────────────────────────────────────────────────────────

interface SearchFieldProps {
  label: string;
  value: string;
  placeholder: string;
  hint?: string;
  /** The key hint at the right, such as "Ctrl K". Hidden once something is typed. */
  shortcut?: string;
  clearLabel: string;
  busyLabel: string;
  status?: "idle" | "interpreting" | "error";
  disabled?: boolean;
  force?: ForceState;
  onChange: (value: string) => void;
  onSubmit: () => void;
  onClear: () => void;
}

export function SearchField({
  label,
  value,
  placeholder,
  hint,
  shortcut,
  clearLabel,
  busyLabel,
  status = "idle",
  disabled,
  force,
  onChange,
  onSubmit,
  onClear,
}: SearchFieldProps) {
  const id = useId();
  const hintId = `${id}-hint`;
  return (
    <form
      className="ui-search"
      role="search"
      onSubmit={(event) => {
        event.preventDefault();
        if (status !== "interpreting") onSubmit();
      }}
    >
      <label className="ui-label" htmlFor={id}>
        {label}
      </label>
      <div
        className="ui-search__box"
        data-status={status}
        data-disabled={disabled ? "true" : undefined}
        data-force={force}
      >
        <Icon name="search" size={20} />
        <input
          id={id}
          type="search"
          value={value}
          placeholder={placeholder}
          disabled={disabled}
          enterKeyHint="search"
          autoComplete="off"
          spellCheck={false}
          aria-describedby={hint ? hintId : undefined}
          aria-invalid={status === "error" ? true : undefined}
          onChange={(event: ChangeEvent<HTMLInputElement>) => {
            onChange(event.target.value);
          }}
        />
        {status === "interpreting" ? (
          <span role="status" className="inline-flex">
            <Icon name="spinner" size={20} className="ui-spinner" />
            <span className="sr-only">{busyLabel}</span>
          </span>
        ) : value ? (
          <IconButton icon="close" label={clearLabel} onClick={onClear} disabled={disabled} />
        ) : shortcut ? (
          <kbd className="ui-kbd">{shortcut}</kbd>
        ) : null}
      </div>
      {hint ? (
        <p id={hintId} className="ui-field__note">
          {hint}
        </p>
      ) : null}
    </form>
  );
}

// ── field chip: one filled-in line of the interpreted query ─────────────

interface FieldChipProps {
  label: string;
  value: string;
  removeLabel: string;
  state?: "rest" | "editing" | "invalid" | "disabled";
  force?: ForceState;
  /** Show a state on the remove button itself, without a pointer. */
  removeForce?: ForceState;
  onRemove?: () => void;
}

export function FieldChip({
  label,
  value,
  removeLabel,
  state = "rest",
  force,
  removeForce,
  onRemove,
}: FieldChipProps) {
  return (
    <div className="ui-chip" data-state={state} data-force={force}>
      <span className="ui-label">{label}</span>
      <div className="ui-chip__value">
        <span title={value}>{value}</span>
        <button
          type="button"
          className="ui-chip__remove"
          aria-label={removeLabel}
          disabled={state === "disabled"}
          data-force={removeForce}
          onClick={onRemove}
        >
          <Icon name="close" size={16} />
        </button>
      </div>
    </div>
  );
}

// ── select ───────────────────────────────────────────────────────────────

interface SelectProps extends SelectHTMLAttributes<HTMLSelectElement> {
  label: string;
  options: readonly { value: string; text: string }[];
  force?: ForceState;
}

export function Select({ label, options, force, ...rest }: SelectProps) {
  return (
    <span className="ui-select">
      <select {...rest} aria-label={label} data-force={force}>
        {options.map((option) => (
          <option key={option.value} value={option.value}>
            {option.text}
          </option>
        ))}
      </select>
      <Icon name="chevron" />
    </span>
  );
}

// ── checkbox ─────────────────────────────────────────────────────────────

interface CheckboxProps extends Omit<InputHTMLAttributes<HTMLInputElement>, "type"> {
  children: ReactNode;
  force?: ForceState;
  indeterminate?: boolean;
}

export function Checkbox({ children, force, indeterminate, ...rest }: CheckboxProps) {
  return (
    <label className="ui-check" data-force={force}>
      <input
        {...rest}
        type="checkbox"
        ref={(node) => {
          if (node) node.indeterminate = Boolean(indeterminate);
        }}
      />
      <span>{children}</span>
    </label>
  );
}
