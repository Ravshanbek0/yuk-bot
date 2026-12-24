import { useI18n } from "../../i18n/I18nProvider";
import { Banner } from "../../ui/Feedback";
import { FieldChip } from "../../ui/Field";

export interface InterpretedField {
  id: string;
  label: string;
  value: string;
}

export type InterpretationNotice = "fallback" | "error" | "rateLimited";

interface InterpretationPanelProps {
  fields: readonly InterpretedField[];
  /** How many loads match; `null` while the search is running. */
  found: number | null;
  notice?: InterpretationNotice;
  onRemove: (id: string) => void;
}

/**
 * What the search understood, as a filled-in form. Every field can be removed or edited, so a
 * wrong reading costs one click: the visitor never has to retype the sentence.
 */
export function InterpretationPanel({ fields, found, notice, onRemove }: InterpretationPanelProps) {
  const { t } = useI18n();
  return (
    <section className="ui-panel interp" aria-label={t("search.interpretation")}>
      <header className="interp__head">
        <span className="ui-label">{t("search.interpretation")}</span>
        <span className="interp__hint">{t("search.editable")}</span>
      </header>
      {notice ? (
        <Banner tone={notice === "fallback" ? "warn" : "danger"}>
          {notice === "fallback"
            ? t("search.fallback")
            : notice === "rateLimited"
              ? t("search.rateLimited")
              : t("search.error")}
        </Banner>
      ) : null}
      {fields.length > 0 ? (
        <div className="interp__grid">
          {fields.map((field) => (
            <FieldChip
              key={field.id}
              label={field.label}
              value={field.value}
              removeLabel={t("field.remove", { field: field.label })}
              onRemove={() => {
                onRemove(field.id);
              }}
            />
          ))}
        </div>
      ) : null}
      {found !== null ? (
        <p className="interp__count">{t("search.found", { count: found })}</p>
      ) : null}
    </section>
  );
}
