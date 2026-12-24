import type { ButtonHTMLAttributes, ReactNode, Ref } from "react";

import { Icon, type IconName } from "./Icon";

/** `force` shows a state without a pointer ("hover", "pressed", "focus"); for /design and screenshots. */
export type ForceState = string | undefined;

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "primary" | "secondary" | "ghost";
  size?: "md" | "sm";
  loading?: boolean;
  icon?: IconName;
  iconEnd?: IconName;
  /** Let a long label (Russian) wrap onto two lines instead of widening the button. */
  wrap?: boolean;
  force?: ForceState;
  ref?: Ref<HTMLButtonElement>;
  children: ReactNode;
}

export function Button({
  variant = "secondary",
  size = "md",
  loading = false,
  icon,
  iconEnd,
  wrap = false,
  force,
  children,
  type = "button",
  onClick,
  disabled,
  ...rest
}: ButtonProps) {
  return (
    <button
      {...rest}
      type={type}
      className={rest.className ? `ui-btn ${rest.className}` : "ui-btn"}
      data-variant={variant}
      data-size={size}
      data-wrap={wrap || undefined}
      data-force={force}
      aria-busy={loading || undefined}
      disabled={disabled}
      onClick={loading ? undefined : onClick}
    >
      {loading ? (
        <Icon name="spinner" className="ui-spinner" />
      ) : icon ? (
        <Icon name={icon} />
      ) : null}
      <span>{children}</span>
      {iconEnd && !loading ? <Icon name={iconEnd} /> : null}
    </button>
  );
}

interface IconButtonProps extends Omit<ButtonHTMLAttributes<HTMLButtonElement>, "children"> {
  icon: IconName;
  /** The accessible name: an icon button has no visible text. */
  label: string;
  size?: "sm" | "md";
  /** A toggle: `true` shows it pressed. Leave undefined for a plain button. */
  pressed?: boolean;
  boxed?: boolean;
  force?: ForceState;
  ref?: Ref<HTMLButtonElement>;
}

export function IconButton({
  icon,
  label,
  size = "sm",
  pressed,
  boxed = false,
  force,
  type = "button",
  ...rest
}: IconButtonProps) {
  return (
    <button
      {...rest}
      type={type}
      className={rest.className ? `ui-iconbtn ${rest.className}` : "ui-iconbtn"}
      aria-label={label}
      aria-pressed={pressed}
      data-size={size}
      data-boxed={boxed || undefined}
      data-force={force}
    >
      <Icon name={icon} size={size === "md" ? 20 : 16} />
    </button>
  );
}
