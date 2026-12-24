// When a card is added above the others, the others are pushed down. Instead of jumping, each
// one starts at its old position and slides to the new one (a FLIP animation): only `transform`
// changes, so it never forces layout while it runs.

import { useLayoutEffect, useRef, type RefObject } from "react";

import { prefersReducedMotion } from "../../lib/motion";

export function useFlip(container: RefObject<HTMLElement | null>, keys: readonly string[]) {
  const previous = useRef(new Map<string, number>());
  const signature = keys.join("|");

  useLayoutEffect(() => {
    const root = container.current;
    if (!root) return;
    const cards = Array.from(root.querySelectorAll<HTMLElement>("[data-load]"));
    const next = new Map<string, number>();
    // offsetTop is measured inside the (positioned) list, so scrolling between two renders does not count as movement.
    for (const card of cards) next.set(card.dataset.load ?? "", card.offsetTop);

    if (!prefersReducedMotion() && previous.current.size > 0) {
      const viewport = window.innerHeight;
      for (const card of cards) {
        const id = card.dataset.load ?? "";
        const before = previous.current.get(id);
        const after = next.get(id);
        if (before === undefined || after === undefined) continue;
        const delta = before - after;
        const top = card.getBoundingClientRect().top;
        // Cards far outside the screen are not worth animating.
        if (Math.abs(delta) < 1 || top > viewport * 1.5 || top < -viewport) continue;
        card.animate(
          [{ transform: `translateY(${String(delta)}px)` }, { transform: "translateY(0)" }],
          { duration: 220, easing: "cubic-bezier(0, 0, 0, 1)" },
        );
      }
    }
    previous.current = next;
    // Only a change in which cards there are, or their order, is worth measuring.
  }, [signature, container]);
}
