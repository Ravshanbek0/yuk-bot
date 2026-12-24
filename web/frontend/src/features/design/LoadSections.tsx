import { useState } from "react";

import type { Load, LocationRef } from "../../lib/domain";
import { LoadCard, LoadSkeleton } from "../loads/LoadCard";
import { Section, Spec, States } from "./Specimen";
import { fixtures } from "./fixtures";

// The snapshot's own time, so the relative times on the cards are the same on every visit.
const NOW = new Date(fixtures.generatedAt);

const base = fixtures.loads[0];
if (!base) throw new Error("The design fixtures have no loads");

function placeRef(slug: string): LocationRef {
  const place = fixtures.places.find((p) => p.slug === slug);
  if (!place) throw new Error(`fixture place ${slug} missing`);
  return place;
}

/** Variants of one real demo load, each one an edge case a card must survive. */
const variants = {
  full: base,
  noWeightNoPrice: {
    ...base,
    public_id: "edge-missing",
    weight_tons: null,
    volume_m3: null,
    truck_type: null,
    price_amount: null,
    price_currency: null,
    price_negotiable: false,
  },
  negotiable: {
    ...base,
    public_id: "edge-negotiable",
    price_amount: null,
    price_currency: null,
    price_negotiable: true,
  },
  usd: { ...base, public_id: "edge-usd", price_amount: "1850.00", price_currency: "USD" as const },
  foreign: {
    ...base,
    public_id: "edge-foreign",
    origin: placeRef("almaty"),
    destination: placeRef("tashkent"),
  },
  expired: { ...base, public_id: "edge-expired", status: "expired" as const },
  closed: { ...base, public_id: "edge-closed", status: "closed" as const },
  long: {
    ...base,
    public_id: "edge-long",
    origin: {
      ...placeRef("tashkent"),
      name_uz: "Qoraqalpogʻiston Respublikasi, Moʻynoq tumani",
      name_ru: "Республика Каракалпакстан, Муйнакский район",
      name_en: "Republic of Karakalpakstan, Muynak district",
    },
    destination: {
      ...placeRef("samarkand"),
      name_uz: "Samarqand viloyati, Pastdargʻom tumani markazi",
      name_ru: "Самаркандская область, центр Пастдаргомского района",
      name_en: "Samarkand region, Pastdargom district centre",
    },
  },
};

export function LoadCardSection() {
  const [selected, setSelected] = useState<string | null>(fixtures.loads[1]?.public_id ?? null);
  const none = () => undefined;
  const card = (load: Load, props: Partial<Parameters<typeof LoadCard>[0]> = {}) => (
    <LoadCard load={load} now={NOW} onSelect={none} {...props} />
  );

  return (
    <Section
      id="load-card"
      title="The load card"
      lead="The component the product is made of. Three beats: where the load goes (origin and destination joined by a line, hollow dot where the cargo starts, solid where it ends), what it is (cargo, weight, truck as quiet chips), what it pays (right, bold). Opened, the card shows every field and the contact action in place. The same line is drawn on the map."
    >
      <Spec
        title="States"
        note="Rest, hover, focus, selected (open), freshly arrived, and the loading skeleton. Hover and focus are forced here with data-force; they are the real CSS states."
      >
        <States
          items={[
            ["rest", card(variants.full), "wide"],
            ["hover", card(variants.full, { force: "hover" }), "wide"],
            ["focus", card(variants.full, { force: "focus" }), "wide"],
            ["selected: open", card(variants.full, { selected: true }), "wide"],
            ["fresh: just arrived", card(variants.full, { fresh: true }), "wide"],
            ["skeleton", <LoadSkeleton />, "wide"],
          ]}
        />
      </Spec>

      <Spec
        title="Data edge cases"
        note="Missing values stay missing: a dash with an accessible “no data”, never a zero or a guess. A price that is open to negotiation says so. Other currencies and foreign endpoints use the same card."
      >
        <States
          items={[
            ["no weight, truck or price", card(variants.noWeightNoPrice), "wide"],
            ["same, open", card(variants.noWeightNoPrice, { selected: true }), "wide"],
            ["price negotiable", card(variants.negotiable, { selected: true }), "wide"],
            ["USD", card(variants.usd), "wide"],
            ["foreign origin", card(variants.foreign), "wide"],
            ["expired", card(variants.expired, { selected: true }), "wide"],
            ["closed", card(variants.closed), "wide"],
          ]}
        />
      </Spec>

      <Spec
        title="Long names"
        note="Place names truncate with an ellipsis and keep their full text in the title; the open card wraps any value. A stress test with made-up long names, in all three languages through the language switch above."
      >
        <States items={[["long place names, closed and open", <LongPair />, "full"]]} />
      </Spec>

      <Spec
        title="In a list"
        note="A stack of real demo loads. Click or press Enter on one to open it; one is open at a time, and that same selection is what the map highlights."
      >
        <div className="ds-list" role="listbox" aria-label="Loads">
          {fixtures.loads.slice(0, 6).map((load, index) => (
            <LoadCard
              key={load.public_id}
              load={load}
              now={NOW}
              fresh={index === 0}
              selected={selected === load.public_id}
              onSelect={(id) => {
                setSelected((current) => (current === id ? null : id));
              }}
            />
          ))}
        </div>
      </Spec>
    </Section>
  );
}

function LongPair() {
  return (
    <div className="ds-list">
      <LoadCard load={variants.long} now={NOW} onSelect={() => undefined} />
      <LoadCard load={variants.long} now={NOW} selected onSelect={() => undefined} />
    </div>
  );
}

export { NOW, variants };
