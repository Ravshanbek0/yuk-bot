import { useState } from "react";

import { I18nProvider, useI18n } from "../../i18n/I18nProvider";
import { createTranslator, formatNumber, languages } from "../../i18n/translate";
import { Button } from "../../ui/Button";
import { Banner, Stat } from "../../ui/Feedback";
import { FieldChip } from "../../ui/Field";
import { routeId } from "../map/data";
import { LazyMap } from "../map/LazyMap";
import { tilesUrl } from "../map/config";
import { WaybillCard } from "../loads/WaybillCard";
import { Section, Spec } from "./Specimen";
import { fixtures } from "./fixtures";
import { NOW, variants } from "./LoadSections";

const [busiest, second] = [...fixtures.routes].sort((a, b) => b.count - a.count);
const busiestId = busiest ? routeId(busiest.origin, busiest.destination) : null;
const secondId = second ? routeId(second.origin, second.destination) : null;

export function MapSection() {
  const { lang } = useI18n();
  const [selected, setSelected] = useState<string | null>(null);
  const [hovered, setHovered] = useState<string | null>(null);

  return (
    <Section
      id="map"
      title="Map"
      lead="One custom style per theme, drawn from the same tokens as the interface: muted land, quiet labels, only the roads that matter. Routes are arcs that bend to the left of travel, so the two directions of a corridor part and the bend itself says which way the cargo goes. Thickness is the number of loads. Hovering or selecting a route brings it forward and fades the rest."
    >
      <Spec
        title="Light, interactive"
        note="Hover a route to bring it forward, click it to select it, click empty ground to clear. Zoom is limited to what the product uses, and the buttons disable at the limits."
      >
        <div className="ds-maps">
          <LazyMap
            routes={fixtures.routes}
            places={fixtures.places}
            theme="light"
            lang={lang}
            tilesUrl={tilesUrl}
            selectedRouteId={selected}
            hoveredRouteId={hovered}
            onSelectRoute={setSelected}
            onHoverRoute={setHovered}
          />
          <LazyMap
            routes={fixtures.routes}
            places={fixtures.places}
            theme="dark"
            lang={lang}
            tilesUrl={tilesUrl}
            selectedRouteId={busiestId}
            hoveredRouteId={secondId}
            interactive={false}
          />
        </div>
        <p className="ds-caption">
          left: pointer on a route, nothing selected. right: busiest route selected (stamp colour,
          ends marked: hollow origin, solid destination), another route under the pointer.
        </p>
      </Spec>

      <Spec
        title="Without tiles"
        note="The land and borders are bundled with the page and the place names come from our own data, so if the tile server is down or the visitor is offline the map still shows the country, the routes and the cities. Nothing here depends on a third party to be usable."
      >
        <div className="ds-maps">
          <LazyMap
            routes={fixtures.routes}
            places={fixtures.places}
            theme="light"
            lang={lang}
            selectedRouteId={busiestId}
            interactive={false}
          />
          <LazyMap
            routes={fixtures.routes}
            places={fixtures.places}
            theme="dark"
            lang={lang}
            interactive={false}
          />
        </div>
      </Spec>
    </Section>
  );
}

export function StressSection() {
  const { lang, t: tr } = useI18n();
  const [count, setCount] = useState(998);
  return (
    <Section
      id="stress"
      title="Stress tests"
      lead="Russian text runs about 30% longer than Uzbek, long place names exist, and the page must hold at 360 px. Each column below is 328 px wide, the content width of a 360 px phone, and shows the same components in one language."
    >
      <Spec title="Same components, three languages, phone width">
        <div className="ds-states">
          {languages.map((l) => {
            const t = createTranslator(l);
            return (
              <div className="ds-state" key={l} lang={l}>
                <I18nProvider initialLang={l} scoped>
                  <div className="ds-phone">
                    <div className="ds-list" style={{ width: "100%" }}>
                      <WaybillCard
                        load={variants.full}
                        now={NOW}
                        selected
                        onSelect={() => undefined}
                      />
                      <Button variant="primary" wrap iconEnd="arrow">
                        {t("load.contact")}
                      </Button>
                      <FieldChip
                        label={t("field.destination")}
                        value={variants.long.destination.name_uz}
                        removeLabel={t("field.remove", { field: t("field.destination") })}
                      />
                      <Banner tone="warn">{t("search.fallback")}</Banner>
                    </div>
                  </div>
                </I18nProvider>
                <p className="ds-caption">{l}</p>
              </div>
            );
          })}
        </div>
      </Spec>

      <Spec
        title="Numbers do not jump"
        note="A figure is set in tabular digits and keeps a reserved width, so 998 becoming 1 000 moves nothing next to it."
      >
        <div className="ds-states">
          <Stat
            value={count}
            label={tr("ledger.loads", { count })}
            format={(value) => formatNumber(value, lang)}
          />
          <Button
            icon="plus"
            onClick={() => {
              setCount((value) => value + 1);
            }}
          >
            +1
          </Button>
          <Button
            icon="refresh"
            onClick={() => {
              setCount(998);
            }}
          >
            998
          </Button>
        </div>
      </Spec>
    </Section>
  );
}
