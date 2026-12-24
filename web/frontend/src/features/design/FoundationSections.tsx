import { useState } from "react";

import { contrast } from "../../design/contrast";
import {
  borderWidth,
  colorVar,
  contrastPairs,
  duration,
  easing,
  fontWeights,
  iconStroke,
  palettes,
  radius,
  space,
  target,
  themeNames,
  tracking,
  typeScale,
  zIndex,
  type ColorName,
} from "../../design/tokens";
import { prefersReducedMotion } from "../../lib/motion";
import { Button } from "../../ui/Button";
import { Icon, iconNames } from "../../ui/Icon";
import { Section, Spec } from "./Specimen";

export function PrinciplesSection() {
  const rules: readonly (readonly [string, string])[] = [
    [
      "Calm, not loud",
      "A cool grey page, white cards, slate ink and one teal accent. No gradients, no blur, no glowing shapes.",
    ],
    [
      "One accent, one meaning",
      "The accent colour marks what is live and what you can act on. It never decorates, so when it appears it means something.",
    ],
    [
      "Hairlines over shadows",
      "A resting card has a one-pixel line and the faintest shadow. Only a layer that floats above the page (a toast, a popover, the map controls) casts a real one.",
    ],
    [
      "Figures that stay put",
      "Numbers use fixed-width figures, so a list of weights and prices lines up and a changing count never moves its neighbours.",
    ],
    [
      "The list leads, the map helps",
      "A driver reads the list. The map stays quiet until a load is opened, then it shows where that one load goes: both ends named, the line in the accent colour. The same hollow-to-solid line is on the card and on the map.",
    ],
    [
      "State is never colour alone",
      "Errors have an icon and words. Selection has a heavier border. Every control shows rest, hover, focus, pressed and disabled.",
    ],
  ];
  return (
    <Section
      id="principles"
      title="Principles"
      lead="A calm, modern interface: list first, map second. Six rules that every token and component follows."
    >
      <ul className="ds-principles">
        {rules.map(([name, text]) => (
          <li key={name}>
            <b>{name}</b>
            <span>{text}</span>
          </li>
        ))}
      </ul>
    </Section>
  );
}

const colorGroups: readonly (readonly [string, readonly ColorName[]])[] = [
  ["Surfaces and text", ["canvas", "surface", "ink", "ink2", "ink3"]],
  ["Lines", ["rule", "rule2", "edge"]],
  ["Accent: live and primary action", ["accent", "accentFg", "accentSoft"]],
  ["State", ["ok", "okSoft", "warn", "warnSoft", "danger", "dangerSoft"]],
  [
    "Map",
    [
      "mapSea",
      "mapLand",
      "mapLandOther",
      "mapBorder",
      "mapRegion",
      "mapRoad",
      "mapRoadCasing",
      "mapRiver",
    ],
  ],
];

const ratio = (value: number) => value.toFixed(2);

export function ColourSection() {
  return (
    <Section
      id="colour"
      title="Colour"
      lead="Light and dark are two palettes built separately, not one inverted: dark surfaces get lighter as they rise, and the accent is brightened to keep its contrast on a dark ground. Every value below comes from src/design/tokens.ts, the same file the CSS and the map style are generated from."
    >
      {colorGroups.map(([group, names]) => (
        <Spec key={group} title={group}>
          <div className="ds-table-wrap">
            <table className="ds-table">
              <thead>
                <tr>
                  <th scope="col">Token</th>
                  <th scope="col">CSS variable</th>
                  {themeNames.map((theme) => (
                    <th scope="col" key={theme}>
                      {theme}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {names.map((name) => (
                  <tr key={name}>
                    <th scope="row">{name}</th>
                    <td className="ds-mono">{colorVar(name)}</td>
                    {themeNames.map((theme) => (
                      <td key={theme}>
                        <span className="ds-swatch" style={{ background: palettes[theme][name] }} />
                        <span className="ds-mono">{palettes[theme][name]}</span>
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Spec>
      ))}

      <Spec
        title="Contrast, measured"
        note="WCAG AA: 4.5 for text, 3 for control edges and icons. Each ratio is computed in the browser from the two hex values; the test suite checks the same list, so a palette change that breaks a pair fails the build."
      >
        <div className="ds-table-wrap">
          <table className="ds-table">
            <thead>
              <tr>
                <th scope="col">Pair</th>
                <th scope="col">Used for</th>
                <th scope="col" className="num">
                  Needs
                </th>
                {themeNames.map((theme) => (
                  <th scope="col" className="num" key={theme}>
                    {theme}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {contrastPairs.map(([fg, bg, min, use]) => (
                <tr key={`${fg}-${bg}-${use}`}>
                  <td className="ds-mono">
                    {fg} on {bg}
                  </td>
                  <td>{use}</td>
                  <td className="num">{min}</td>
                  {themeNames.map((theme) => {
                    const value = contrast(palettes[theme][fg], palettes[theme][bg]);
                    const ok = value >= min;
                    return (
                      <td className="num" key={theme}>
                        <span className={ok ? "ds-pass" : "ds-fail"}>
                          <Icon name={ok ? "check" : "alert"} />
                          {ratio(value)}
                        </span>
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Spec>
    </Section>
  );
}

const uzLatin = "Toshkentdan Qoʻqonga 20 tonna oʻgʻit, gʻalla va moʻynali mahsulotlar";
const uzCyrillic = "Тошкентдан Қўқонга 20 тонна ўғит, ғалла ва ҳосил маҳсулотлари";
const russian = "Ташкент — Самарканд, 12,5 т, по договорённости: цемент, зерно, мука";

export function TypeSection() {
  return (
    <Section
      id="type"
      title="Type"
      lead="One self-hosted family. Onest is a variable sans with tabular figures; it sets the interface, the figures and the map labels. It covers Uzbek Latin, Uzbek Cyrillic and Russian (checked glyph by glyph, see docs/DECISIONS.md)."
    >
      <Spec
        title="Scale"
        note="Every step has an even line height on a 2 px grid. Body text is 15/22."
      >
        <div className="ds-type">
          {Object.entries(typeScale).map(([name, [size, line]]) => (
            <div className="ds-type-row" key={name}>
              <span className="ds-mono">
                {name} {size}/{line}
              </span>
              <span
                style={{
                  fontSize: `var(--text-${name})`,
                  lineHeight: `var(--text-${name}--line-height)`,
                  fontWeight:
                    name === "display" || name === "2xl" ? fontWeights.bold : fontWeights.regular,
                  letterSpacing: name === "display" || name === "2xl" ? tracking.tight : undefined,
                }}
              >
                Toshkent — Samarqand
              </span>
            </div>
          ))}
        </div>
      </Spec>

      <Spec
        title="Three writing systems"
        note="The Uzbek letters oʻ and gʻ use U+02BB, and the glottal stop uses U+02BC. The data holds a plain apostrophe; the interface converts it for display."
      >
        <div className="ds-type">
          {(
            [
              ["uz latin", uzLatin],
              ["uz cyrillic", uzCyrillic],
              ["russian", russian],
            ] as const
          ).map(([label, text]) => (
            <div className="ds-type-row" key={label}>
              <span className="ds-mono">{label}</span>
              <span
                style={{ fontSize: "var(--text-md)", lineHeight: "var(--text-md--line-height)" }}
              >
                {text}
              </span>
            </div>
          ))}
          <div className="ds-type-row">
            <span className="ds-mono">special letters</span>
            <span style={{ fontSize: "var(--text-lg)", fontFeatureSettings: '"kern"' }}>
              oʻ gʻ Oʻ Gʻ maʼlumot · ў қ ғ ҳ Ў Қ Ғ Ҳ · № — ·
            </span>
          </div>
        </div>
      </Spec>

      <Spec
        title="Weights and figures"
        note="Five weights, no more. Figures are tabular, so a column of numbers is a column and a changing number never moves its neighbours."
      >
        <div className="ds-states">
          {Object.entries(fontWeights).map(([name, weight]) => (
            <div className="ds-state" key={name}>
              <span style={{ fontSize: "var(--text-lg)", fontWeight: weight }}>Qoʻqon</span>
              <p className="ds-caption">
                {name} {weight}
              </p>
            </div>
          ))}
          <div className="ds-state">
            <span className="ds-figures">
              <span>1 111,5</span>
              <span>8 888,0</span>
              <span>20,25</span>
              <span>3 300 000</span>
            </span>
            <p className="ds-caption">tabular figures</p>
          </div>
        </div>
      </Spec>
    </Section>
  );
}

export function ScalesSection() {
  const [run, setRun] = useState(false);
  const [reduced] = useState(prefersReducedMotion);
  return (
    <Section
      id="scales"
      title="Space, shape, motion"
      lead="Small, fixed scales. A value that is not on a scale does not appear in a component."
    >
      <Spec
        title="Space"
        note="Eleven steps on a 4 px base; layouts use these and nothing between them."
      >
        <div className="ds-bars">
          {Object.entries(space).map(([step, px]) => (
            <div className="ds-bar" key={step}>
              <span>--spacing-{step}</span>
              <span>{px}</span>
              <i style={{ width: px }} />
            </div>
          ))}
        </div>
      </Spec>

      <Spec
        title="Radius, border, elevation"
        note="Soft, not round: a control is 6 px, a card 10 px, a sheet or dialog 14 px; only a dot is a circle. Structure is carried by hairlines; only a floating layer gets a real shadow."
      >
        <div className="ds-states">
          {Object.entries(radius).map(([name, value]) => (
            <div className="ds-state" key={name}>
              <div
                className="ds-box"
                style={{ borderRadius: value === "999px" ? "32px" : value }}
              />
              <p className="ds-caption">
                radius {name} {value}
              </p>
            </div>
          ))}
          {Object.entries(borderWidth).map(([name, value]) => (
            <div className="ds-state" key={name}>
              <div className="ds-line" style={{ height: value }} />
              <p className="ds-caption">
                border {name} {value}
              </p>
            </div>
          ))}
          <div className="ds-state">
            <div className="ds-float">flat: a line</div>
            <p className="ds-caption">on the page</p>
          </div>
          <div className="ds-state">
            <div className="ds-float" data-raised="true">
              raised: a shadow
            </div>
            <p className="ds-caption">toast, popover</p>
          </div>
        </div>
      </Spec>

      <Spec
        title="Motion"
        note={`Only transform and opacity animate. Colour, border and background changes snap, so a control answers at once and never sits half-way. Feedback takes ${String(duration.fast)} to ${String(duration.slow)} ms; map and layout changes at most ${String(duration.layout)} ms. With prefers-reduced-motion the movement is dropped and every state change stays. This browser reports reduced motion: ${reduced ? "on" : "off"}.`}
      >
        <div className="ds-table-wrap">
          <table className="ds-table">
            <thead>
              <tr>
                <th scope="col">Token</th>
                <th scope="col" className="num">
                  ms
                </th>
                <th scope="col">Used for</th>
              </tr>
            </thead>
            <tbody>
              {(
                [
                  ["fast", "pressed, tooltip, hover wash on the primary button"],
                  ["base", "a card opening"],
                  ["slow", "a toast arriving, a new card, a figure that changed"],
                  ["map", "the map moving to a selected route"],
                  ["layout", "the ceiling for any layout change"],
                ] as const
              ).map(([name, use]) => (
                <tr key={name}>
                  <td className="ds-mono">--duration-{name}</td>
                  <td className="num">{duration[name]}</td>
                  <td>{use}</td>
                </tr>
              ))}
              {Object.entries(easing).map(([name, value]) => (
                <tr key={name}>
                  <td className="ds-mono">--ease-{name}</td>
                  <td className="num">—</td>
                  <td className="ds-mono">{value}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="ds-states">
          {(["fast", "slow", "layout"] as const).map((name) => (
            <div className="ds-state" key={name} data-wide="true">
              <div className="ds-motion" data-run={run || undefined}>
                <i style={{ transitionDuration: `${String(duration[name])}ms` }} />
              </div>
              <p className="ds-caption">
                {name} {duration[name]} ms, transform only
              </p>
            </div>
          ))}
        </div>
        <div>
          <Button
            onClick={() => {
              setRun((value) => !value);
            }}
            icon="refresh"
          >
            Play
          </Button>
        </div>
      </Spec>

      <Spec
        title="Layers and touch targets"
        note={`Layers: ${Object.entries(zIndex)
          .map(([name, value]) => `${name} ${String(value)}`)
          .join(
            ", ",
          )}. Controls are ${target.compact} on a pointer and ${target.touch} on a touch screen (pointer: coarse).`}
      >
        <div className="ds-states">
          <div className="ds-state">
            <Button size="sm">Compact</Button>
            <p className="ds-caption">pointer: {target.compact}, small 28</p>
          </div>
          <div className="ds-state">
            <div
              style={{
                minHeight: target.touch,
                minWidth: target.touch,
                border: "1px dashed var(--ink-3)",
              }}
            />
            <p className="ds-caption">touch: {target.touch} square</p>
          </div>
        </div>
      </Spec>

      <Spec
        title="Icons"
        note={`One set, drawn on a 24 px grid and stroked at ${String(iconStroke)} px on screen at every size, so a 16 px icon and a 24 px icon look drawn by the same pen. Never an emoji.`}
      >
        <div className="ds-icons">
          {iconNames.map((name) => (
            <div key={name}>
              <span className="ds-icon-sizes">
                <Icon name={name} size={16} />
                <Icon name={name} size={20} />
                <Icon name={name} size={24} />
              </span>
              <span className="ds-caption">{name}</span>
            </div>
          ))}
        </div>
      </Spec>
    </Section>
  );
}
