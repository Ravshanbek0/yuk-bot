import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";

import { createTranslator, defaultLang, isLang, type Lang, type Translate } from "./translate";

const STORAGE_KEY = "lfm-lang";

interface I18n {
  lang: Lang;
  setLang: (lang: Lang) => void;
  t: Translate;
}

const I18nContext = createContext<I18n | null>(null);

function storedLang(): Lang {
  try {
    const value = window.localStorage.getItem(STORAGE_KEY);
    if (isLang(value)) return value;
  } catch {
    // Storage can be blocked (private mode, embedded frames); the default is fine.
  }
  return defaultLang;
}

interface I18nProviderProps {
  children: ReactNode;
  initialLang?: Lang;
  /**
   * A nested provider that only shows a subtree in another language (the /design page shows one
   * card in all three): it leaves <html lang> and the stored choice alone.
   */
  scoped?: boolean;
}

export function I18nProvider({ children, initialLang, scoped = false }: I18nProviderProps) {
  const [lang, setLangState] = useState<Lang>(() => initialLang ?? storedLang());
  const t = useMemo(() => createTranslator(lang), [lang]);

  useEffect(() => {
    if (!scoped) document.documentElement.lang = lang;
  }, [lang, scoped]);

  const setLang = useCallback(
    (next: Lang) => {
      setLangState(next);
      if (scoped) return;
      try {
        window.localStorage.setItem(STORAGE_KEY, next);
      } catch {
        // Not remembering the choice is acceptable.
      }
    },
    [scoped],
  );

  const value = useMemo(() => ({ lang, setLang, t }), [lang, setLang, t]);
  return <I18nContext value={value}>{children}</I18nContext>;
}

export function useI18n(): I18n {
  const value = useContext(I18nContext);
  if (!value) throw new Error("useI18n must be used inside <I18nProvider>");
  return value;
}
