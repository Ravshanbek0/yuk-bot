import { useI18n } from "../../i18n/I18nProvider";
import { Icon } from "../../ui/Icon";

export interface Chip {
  key: string;
  label: string;
  value: string;
}

interface FilterChipsProps {
  chips: readonly Chip[];
  onRemove: (key: string) => void;
}

/** The filters in force, each one removable with a single press. */
export function FilterChips({ chips, onRemove }: FilterChipsProps) {
  const { t } = useI18n();
  if (chips.length === 0) return null;
  return (
    <ul className="fc" aria-label={t("filters.active")}>
      {chips.map((chip) => (
        <li key={chip.key}>
          <button
            type="button"
            className="fc__chip"
            aria-label={t("field.remove", { field: `${chip.label}: ${chip.value}` })}
            onClick={() => {
              onRemove(chip.key);
            }}
          >
            <span className="fc__k">{chip.label}</span>
            <span className="fc__v">{chip.value}</span>
            <Icon name="close" size={16} />
          </button>
        </li>
      ))}
    </ul>
  );
}
