// @vitest-environment node
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

import { describe, expect, it } from "vitest";

import { AA_NON_TEXT, AA_TEXT, contrast } from "./contrast";
import { colorNames, contrastPairs, palettes, themeNames } from "./tokens";
import { renderTokensCss } from "./tokensCss";

describe("tokens.css", () => {
  it("is exactly what the generator produces from tokens.ts", () => {
    const onDisk = readFileSync(fileURLToPath(new URL("./tokens.css", import.meta.url)), "utf8");
    // A failure here means tokens.ts changed and `npm run tokens` was not run.
    expect(onDisk).toBe(renderTokensCss());
  });
});

describe("palettes", () => {
  it.each(themeNames)("%s has a valid #rrggbb value for every colour", (theme) => {
    for (const name of colorNames) {
      expect(palettes[theme][name], `${theme}.${name}`).toMatch(/^#[0-9a-f]{6}$/i);
    }
  });

  it("builds dark separately: the page is dark and the text is light", () => {
    expect(contrast(palettes.dark.ink, palettes.dark.canvas)).toBeGreaterThan(10);
    expect(palettes.dark.canvas).not.toBe(palettes.light.canvas);
    // Surfaces get lighter as they rise: the card is lighter than the page in dark, the reverse in light.
    expect(contrast(palettes.dark.surface, "#000000")).toBeGreaterThan(
      contrast(palettes.dark.canvas, "#000000"),
    );
    expect(contrast(palettes.light.surface, "#000000")).toBeGreaterThan(
      contrast(palettes.light.canvas, "#000000"),
    );
  });
});

describe("WCAG AA", () => {
  const cases = themeNames.flatMap((theme) =>
    contrastPairs.map(([fg, bg, min, use]) => ({ theme, fg, bg, min, use })),
  );

  it.each(cases)("$theme: $fg on $bg is at least $min ($use)", ({ theme, fg, bg, min }) => {
    expect(contrast(palettes[theme][fg], palettes[theme][bg])).toBeGreaterThanOrEqual(min);
  });

  it("asks for 4.5 for text and 3 for edges and icons, never less", () => {
    for (const [, , min] of contrastPairs) expect([AA_TEXT, AA_NON_TEXT]).toContain(min);
  });

  it("computes the textbook values", () => {
    expect(contrast("#000000", "#ffffff")).toBeCloseTo(21, 5);
    expect(contrast("#777777", "#ffffff")).toBeCloseTo(4.48, 1);
  });
});
