import type { ReactNode } from "react";

import { themeNames } from "../../design/tokens";

export function Section({
  id,
  title,
  lead,
  children,
}: {
  id: string;
  title: string;
  lead?: string;
  children: ReactNode;
}) {
  return (
    <section id={id} className="ds-section" aria-labelledby={`${id}-title`}>
      <header>
        <h2 id={`${id}-title`}>{title}</h2>
        {lead ? <p>{lead}</p> : null}
      </header>
      {children}
    </section>
  );
}

export function Spec({
  title,
  note,
  children,
}: {
  title: string;
  note?: string;
  children: ReactNode;
}) {
  return (
    <div className="ds-spec">
      <header>
        <h3>{title}</h3>
        {note ? <p>{note}</p> : null}
      </header>
      {children}
    </div>
  );
}

type Item = readonly [caption: string, node: ReactNode, layout?: "wide" | "full"];

/** One component, one cell per state, each cell captioned with the state it shows. */
export function States({ items }: { items: readonly Item[] }) {
  return (
    <div className="ds-states">
      {items.map(([caption, node, layout]) => (
        <div
          className="ds-state"
          key={caption}
          data-wide={layout === "wide" || undefined}
          data-full={layout === "full" || undefined}
        >
          {node}
          <p className="ds-caption">{caption}</p>
        </div>
      ))}
    </div>
  );
}

/** The same content on the light and on the dark theme: the two are built separately, so both are shown. */
export function Pair({ children }: { children: ReactNode }) {
  return (
    <div className="ds-pair">
      {themeNames.map((theme) => (
        <div className="ds-theme" data-theme={theme} key={theme}>
          <span className="ui-label">{theme}</span>
          {children}
        </div>
      ))}
    </div>
  );
}
