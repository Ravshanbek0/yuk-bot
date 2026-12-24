import { useTheme } from "../../design/ThemeProvider";
import { useI18n } from "../../i18n/I18nProvider";
import { languages, type Lang } from "../../i18n/translate";
import { Badge, ConnectionStatus, Stat, type ConnectionState } from "../../ui/Feedback";
import { IconButton } from "../../ui/Button";
import { Icon } from "../../ui/Icon";
import { Segmented } from "../../ui/Segmented";
import { Select } from "../../ui/Field";
import { formatNumber } from "../../i18n/translate";
import { clockTime } from "../../i18n/format";
import type { Overview } from "../loads/queries";

const langNames: Record<Lang, string> = { uz: "UZ", ru: "RU", en: "EN" };

function shortcutLabel(): string {
  const agent = typeof navigator === "undefined" ? "" : navigator.userAgent;
  return /mac|iphone|ipad/i.test(agent) ? "⌘ K" : "Ctrl K";
}

interface AppHeaderProps {
  compact: boolean;
  onOpenPalette: () => void;
}

export function AppHeader({ compact, onOpenPalette }: AppHeaderProps) {
  const { lang, setLang, t } = useI18n();
  const { theme, toggle } = useTheme();
  const options = languages.map((value) => ({ value, text: langNames[value] }));
  return (
    <header className="mh">
      <div className="mh__top">
        <div className="mh__brand">
          <span className="mh__logo" aria-hidden="true">
            <Icon name="route" size={20} />
          </span>
          <h1>{t("app.name")}</h1>
          <span className="mh__demo">
            <Badge size="sm" tone="warn">
              {t("badge.demo")}
            </Badge>
          </span>
        </div>

        <button
          type="button"
          className="mh__find"
          aria-label={t("nav.search")}
          aria-keyshortcuts="Control+K Meta+K"
          onClick={onOpenPalette}
        >
          <Icon name="search" size={20} />
          <span className="mh__q">{t("palette.placeholder")}</span>
          <kbd className="ui-kbd">{shortcutLabel()}</kbd>
        </button>

        <div className="mh__tools">
          {compact ? (
            <Select
              label={t("lang.label")}
              value={lang}
              options={options}
              onChange={(event) => {
                setLang(event.target.value as Lang);
              }}
            />
          ) : (
            <Segmented label={t("lang.label")} options={options} value={lang} onChange={setLang} />
          )}
          <IconButton
            icon={theme === "light" ? "moon" : "sun"}
            label={theme === "light" ? t("theme.toDark") : t("theme.toLight")}
            onClick={toggle}
          />
        </div>
      </div>
    </header>
  );
}

interface TotalsProps {
  overview: Overview | undefined;
  connection: ConnectionState;
  lastEventAt: Date | null;
}

/** The running totals under the header: connection, loads, routes, last 24 hours. */
export function Totals({ overview, connection, lastEventAt }: TotalsProps) {
  const { lang, t } = useI18n();
  const format = (value: number) => formatNumber(value, lang);
  const loads = overview?.active_loads ?? null;
  const routes = overview?.active_routes ?? null;
  const day = overview?.posted_last_24h ?? null;
  return (
    <div className="ledger">
      <div className="ledger__cell">
        <ConnectionStatus
          state={connection}
          labels={{
            live: t("status.live"),
            reconnecting: t("status.reconnecting"),
            offline: t("status.offline"),
          }}
          {...(connection !== "live" && lastEventAt
            ? { detail: t("status.lastUpdate", { time: clockTime(lastEventAt.toISOString()) }) }
            : {})}
        />
      </div>
      <div className="ledger__cell">
        <Stat
          value={loads}
          digits={5}
          format={format}
          label={t("ledger.loads", { count: loads ?? 0 })}
        />
      </div>
      <div className="ledger__cell">
        <Stat
          value={routes}
          digits={4}
          format={format}
          label={t("ledger.routes", { count: routes ?? 0 })}
        />
      </div>
      <div className="ledger__cell ledger__day">
        <Stat value={day} digits={4} format={format} label={t("ledger.last24h")} />
      </div>
      <p className="ledger__note">{t("demo.note")}</p>
    </div>
  );
}
