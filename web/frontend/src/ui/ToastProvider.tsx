import {
  createContext,
  useCallback,
  useContext,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from "react";

import { useI18n } from "../i18n/I18nProvider";
import { Toast, type ToastTone } from "./Feedback";
import { Button } from "./Button";

export interface ToastInput {
  tone?: ToastTone;
  title?: string;
  message: string;
  action?: { label: string; onClick: () => void };
}

interface ToastItem extends ToastInput {
  id: number;
}

const MAX_VISIBLE = 3;
const LIFETIME_MS = 6000;

const ToastContext = createContext<((toast: ToastInput) => void) | null>(null);

/** Newest toast at the bottom, at most three on screen, each gone after six seconds. */
export function ToastProvider({ children }: { children: ReactNode }) {
  const { t } = useI18n();
  const [items, setItems] = useState<ToastItem[]>([]);
  const nextId = useRef(1);
  const timers = useRef(new Map<number, number>());

  const dismiss = useCallback((id: number) => {
    const timer = timers.current.get(id);
    if (timer !== undefined) window.clearTimeout(timer);
    timers.current.delete(id);
    setItems((current) => current.filter((item) => item.id !== id));
  }, []);

  const push = useCallback(
    (input: ToastInput) => {
      const id = nextId.current++;
      setItems((current) => [...current.slice(-(MAX_VISIBLE - 1)), { ...input, id }]);
      // A danger toast stays until it is closed: it explains something the user has to act on.
      if (input.tone !== "danger") {
        timers.current.set(
          id,
          window.setTimeout(() => {
            dismiss(id);
          }, LIFETIME_MS),
        );
      }
    },
    [dismiss],
  );

  const region = (
    <div className="ui-toast-region" aria-live="polite">
      {items.map((item) => (
        <Toast
          key={item.id}
          tone={item.tone}
          title={item.title}
          closeLabel={t("action.close")}
          onClose={() => {
            dismiss(item.id);
          }}
          action={
            item.action ? (
              <Button
                size="sm"
                variant="ghost"
                onClick={() => {
                  item.action?.onClick();
                  dismiss(item.id);
                }}
              >
                {item.action.label}
              </Button>
            ) : undefined
          }
        >
          {item.message}
        </Toast>
      ))}
    </div>
  );

  const value = useMemo(() => push, [push]);
  return (
    <ToastContext value={value}>
      {children}
      {region}
    </ToastContext>
  );
}

export function useToast(): (toast: ToastInput) => void {
  const push = useContext(ToastContext);
  if (!push) throw new Error("useToast must be used inside <ToastProvider>");
  return push;
}
