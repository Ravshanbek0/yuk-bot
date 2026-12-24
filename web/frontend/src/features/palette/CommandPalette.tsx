import { useId, useMemo, useState, type KeyboardEvent } from "react";

import { useTheme } from "../../design/ThemeProvider";
import { useI18n } from "../../i18n/I18nProvider";
import { placeName } from "../../i18n/format";
import { languages, type Lang } from "../../i18n/translate";
import { useDebounced } from "../../lib/hooks";
import { Dialog } from "../../ui/Dialog";
import { Icon, type IconName } from "../../ui/Icon";
import { suggestionOption } from "../home/labels";
import { useBusiestRoutes, usePlaceSearch } from "../loads/queries";

const languageNames: Record<Lang, string> = {
  uz: "Oʻzbekcha",
  ru: "Русский",
  en: "English",
};

interface Item {
  id: string;
  group: "places" | "routes" | "actions";
  icon: IconName;
  label: string;
  detail?: string | undefined;
  run: () => void;
}

interface CommandPaletteProps {
  open: boolean;
  onClose: () => void;
  onPickOrigin: (slug: string) => void;
  onPickDestination: (slug: string) => void;
  onPickRoute: (origin: string, destination: string) => void;
  /** Present only while there is something to clear. */
  onClearFilters: (() => void) | undefined;
}

/** Normalise for matching: case and the odd apostrophe must not hide a result. */
function fold(text: string): string {
  return text.toLowerCase().replace(/[ʻʼ'’`]/g, "");
}

export function CommandPalette(props: CommandPaletteProps) {
  const { t } = useI18n();
  return (
    <Dialog open={props.open} onClose={props.onClose} label={t("palette.title")} variant="top">
      <PaletteBody {...props} />
    </Dialog>
  );
}

function PaletteBody({
  onClose,
  onPickOrigin,
  onPickDestination,
  onPickRoute,
  onClearFilters,
}: CommandPaletteProps) {
  const { lang, setLang, t } = useI18n();
  const { theme, toggle } = useTheme();
  const id = useId();
  const [query, setQuery] = useState("");
  const [active, setActive] = useState(0);
  const debounced = useDebounced(query.trim(), 160);
  const places = usePlaceSearch(debounced, true);
  const busiest = useBusiestRoutes(true);
  const needle = fold(query.trim());

  const items = useMemo(() => {
    const run = (action: () => void) => () => {
      onClose();
      action();
    };
    const result: Item[] = [];

    if (needle !== "") {
      for (const place of places.data ?? []) {
        const option = suggestionOption(place, lang);
        result.push({
          id: `from-${place.slug}`,
          group: "places",
          icon: "pin",
          label: t("palette.from", { place: option.text }),
          detail: option.detail,
          run: run(() => {
            onPickOrigin(place.slug);
          }),
        });
        result.push({
          id: `to-${place.slug}`,
          group: "places",
          icon: "pin",
          label: t("palette.to", { place: option.text }),
          detail: option.detail,
          run: run(() => {
            onPickDestination(place.slug);
          }),
        });
      }
    }

    for (const route of busiest.data?.routes ?? []) {
      const names = [route.origin, route.destination].flatMap((p) => [
        p.name_uz,
        p.name_ru,
        p.name_en,
      ]);
      if (needle !== "" && !names.some((name) => fold(name).includes(needle))) continue;
      result.push({
        id: `route-${route.origin.slug}-${route.destination.slug}`,
        group: "routes",
        icon: "route",
        label: `${placeName(route.origin, lang)} → ${placeName(route.destination, lang)}`,
        detail: t("count.loads", { count: route.loads }),
        run: run(() => {
          onPickRoute(route.origin.slug, route.destination.slug);
        }),
      });
    }

    const actions: Item[] = [
      {
        id: "theme",
        group: "actions",
        icon: theme === "light" ? "moon" : "sun",
        label: theme === "light" ? t("theme.toDark") : t("theme.toLight"),
        run: run(toggle),
      },
      ...languages
        .filter((value) => value !== lang)
        .map<Item>((value) => ({
          id: `lang-${value}`,
          group: "actions",
          icon: "list",
          label: t("palette.language", { language: languageNames[value] }),
          run: run(() => {
            setLang(value);
          }),
        })),
    ];
    if (onClearFilters) {
      actions.unshift({
        id: "clear",
        group: "actions",
        icon: "close",
        label: t("action.clearFilters"),
        run: run(onClearFilters),
      });
    }
    result.push(...actions.filter((item) => needle === "" || fold(item.label).includes(needle)));
    return result;
  }, [
    needle,
    places.data,
    busiest.data,
    lang,
    theme,
    t,
    toggle,
    setLang,
    onClose,
    onPickOrigin,
    onPickDestination,
    onPickRoute,
    onClearFilters,
  ]);

  const current = Math.min(active, Math.max(0, items.length - 1));
  const searching = needle !== "" && (places.isFetching || debounced !== query.trim());

  function onKeyDown(event: KeyboardEvent<HTMLInputElement>) {
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      const step = event.key === "ArrowDown" ? 1 : -1;
      setActive((value) =>
        items.length === 0
          ? 0
          : (Math.min(value, items.length - 1) + step + items.length) % items.length,
      );
    } else if (event.key === "Enter") {
      event.preventDefault();
      items[current]?.run();
    }
  }

  const titles = {
    places: t("palette.group.places"),
    routes: t("palette.group.routes"),
    actions: t("palette.group.actions"),
  } as const;
  const groups = (["places", "routes", "actions"] as const)
    .map((group) => ({ group, items: items.filter((item) => item.group === group) }))
    .filter((entry) => entry.items.length > 0);

  return (
    <div className="pal">
      <div className="pal__input">
        <Icon name="search" size={20} />
        <input
          role="combobox"
          aria-expanded="true"
          aria-controls={`${id}-list`}
          aria-autocomplete="list"
          aria-label={t("palette.title")}
          aria-activedescendant={items[current] ? `${id}-${items[current].id}` : undefined}
          placeholder={t("palette.placeholder")}
          autoComplete="off"
          spellCheck={false}
          value={query}
          onChange={(event) => {
            setQuery(event.target.value);
            setActive(0);
          }}
          onKeyDown={onKeyDown}
        />
        {searching ? <Icon name="spinner" size={20} className="ui-spinner" /> : null}
        <kbd className="ui-kbd">Esc</kbd>
      </div>

      <div id={`${id}-list`} className="pal__list" role="listbox" aria-label={t("palette.title")}>
        {groups.map(({ group, items: groupItems }) => (
          <div key={group} role="group" aria-label={titles[group]}>
            <p className="pal__group" aria-hidden="true">
              {titles[group]}
            </p>
            {groupItems.map((item) => {
              const index = items.indexOf(item);
              return (
                <div
                  key={item.id}
                  id={`${id}-${item.id}`}
                  role="option"
                  aria-selected={index === current}
                  data-active={index === current || undefined}
                  className="pal__item"
                  onMouseMove={() => {
                    setActive(index);
                  }}
                  onClick={item.run}
                >
                  <Icon name={item.icon} size={16} />
                  <span className="pal__label">{item.label}</span>
                  {item.detail ? <span className="pal__detail">{item.detail}</span> : null}
                </div>
              );
            })}
          </div>
        ))}
        {items.length === 0 && !searching ? (
          <p className="pal__empty">{t("palette.empty")}</p>
        ) : null}
      </div>

      <p className="pal__hint">{t("palette.hint")}</p>
      <p className="sr-only" role="status">
        {items.length > 0 ? t("palette.results", { count: items.length }) : ""}
      </p>
    </div>
  );
}
