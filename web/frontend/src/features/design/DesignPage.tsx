import { Link } from "react-router";

import { useTheme } from "../../design/ThemeProvider";
import { useI18n } from "../../i18n/I18nProvider";
import { languages, type Lang } from "../../i18n/translate";
import { IconButton } from "../../ui/Button";
import { Banner, Stamp } from "../../ui/Feedback";
import { Segmented } from "../../ui/Segmented";
import { ControlsSection } from "./ControlSections";
import { FeedbackSection } from "./FeedbackSection";
import { ColourSection, PrinciplesSection, ScalesSection, TypeSection } from "./FoundationSections";
import { WaybillSection } from "./LoadSections";
import { MapSection, StressSection } from "./MapAndStressSections";

const sections = [
  ["principles", "Principles"],
  ["colour", "Colour"],
  ["type", "Type"],
  ["scales", "Space and motion"],
  ["controls", "Controls"],
  ["feedback", "Feedback"],
  ["waybill", "Waybill"],
  ["map", "Map"],
  ["stress", "Stress tests"],
] as const;

/**
 * The design system, as a page: tokens first, then every component in every state, then the map
 * styles. Prose here is English (it is documentation for whoever reads the code); everything a
 * visitor of the product sees goes through the dictionaries and follows the language switch.
 */
export function DesignPage() {
  const { t, lang, setLang } = useI18n();
  const { theme, toggle } = useTheme();

  return (
    <div className="ds">
      <div className="ds-top">
        <Link to="/" className="ds-brand" style={{ color: "inherit", textDecoration: "none" }}>
          {t("app.name")}
        </Link>
        <nav aria-label="Sections">
          {sections.map(([id, label]) => (
            <a key={id} href={`#${id}`}>
              {label}
            </a>
          ))}
        </nav>
        <div className="ds-top__tools">
          <Segmented
            label={t("lang.label")}
            options={languages.map((value) => ({ value, text: value.toUpperCase() }))}
            value={lang}
            onChange={(value: Lang) => {
              setLang(value);
            }}
          />
          <IconButton
            size="md"
            icon={theme === "dark" ? "sun" : "moon"}
            label={theme === "dark" ? t("theme.toLight") : t("theme.toDark")}
            onClick={toggle}
          />
          <Stamp size="sm" tone="ink">
            {t("badge.demo")}
          </Stamp>
        </div>
      </div>

      <main>
        <header className="ds-hero">
          <span className="ui-label">Design system · direction B</span>
          <h1>Waybill</h1>
          <p>
            Tokens, components and map styles of the Live Freight Map. Every component is shown in
            every state it can be in; the page is also the reference the interface is built from.
          </p>
          <p>
            Use the language switch and the theme button above: everything below, including the
            maps, follows both.
          </p>
          <Banner tone="info">{t("demo.note")}</Banner>
        </header>

        <PrinciplesSection />
        <ColourSection />
        <TypeSection />
        <ScalesSection />
        <ControlsSection />
        <FeedbackSection />
        <WaybillSection />
        <MapSection />
        <StressSection />
      </main>
    </div>
  );
}
