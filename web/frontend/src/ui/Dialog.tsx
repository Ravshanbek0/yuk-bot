import { useEffect, useRef, type ReactNode } from "react";

interface DialogProps {
  open: boolean;
  onClose: () => void;
  /** The accessible name of the dialog. */
  label: string;
  /** `modal` is centred and sized to its content; `full` fills a phone screen. */
  variant?: "modal" | "full" | "top";
  className?: string;
  children: ReactNode;
}

/**
 * A modal built on the native <dialog> element. The browser keeps focus inside it, makes the rest
 * of the page inert, closes it on Escape and gives it back the focus afterwards, which is the
 * part that is easy to get wrong by hand. A click on the backdrop closes it too.
 */
export function Dialog({
  open,
  onClose,
  label,
  variant = "modal",
  className,
  children,
}: DialogProps) {
  const ref = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    const dialog = ref.current;
    if (!dialog) return;
    if (open && !dialog.open) dialog.showModal();
    if (!open && dialog.open) dialog.close();
  }, [open]);

  return (
    <dialog
      ref={ref}
      aria-label={label}
      className={className ? `ui-dialog ${className}` : "ui-dialog"}
      data-variant={variant}
      onClose={onClose}
      onClick={(event) => {
        // A click on the dialog element itself (not on its content) is a click on the backdrop.
        if (event.target === event.currentTarget) onClose();
      }}
    >
      {open ? children : null}
    </dialog>
  );
}
