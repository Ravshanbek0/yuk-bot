// @vitest-environment node
import { existsSync, readFileSync, readdirSync } from "node:fs";
import { fileURLToPath } from "node:url";

import { validateStyleMin } from "@maplibre/maplibre-gl-style-spec";
import { describe, expect, it } from "vitest";

import { colorNames, palettes, themeNames } from "../../design/tokens";
import { languages } from "../../i18n/translate";
import {
  FONTS,
  LAYERS,
  MINOR_PLACES_ZOOM,
  SOURCES,
  OPENFREEMAP_URL,
  buildMapStyle,
  placeFilters,
  withAlpha,
} from "./style";

const publicDir = fileURLToPath(new URL("../../../public/map/", import.meta.url));

const variants = themeNames.flatMap((theme) =>
  languages.flatMap((lang) => [
    { theme, lang, tilesUrl: undefined },
    { theme, lang, tilesUrl: OPENFREEMAP_URL },
  ]),
);

describe("buildMapStyle", () => {
  it.each(variants)("is a valid MapLibre style: $theme, $lang, tiles $tilesUrl", (options) => {
    // `validateStyleMin` is the validator MapLibre itself runs; an empty list means no errors.
    expect(validateStyleMin(buildMapStyle(options))).toEqual([]);
  });

  it("has unique layer ids and every layer points at a source that exists", () => {
    for (const theme of themeNames) {
      const style = buildMapStyle({ theme, lang: "uz", tilesUrl: OPENFREEMAP_URL });
      const ids = style.layers.map((layer) => layer.id);
      expect(new Set(ids).size).toBe(ids.length);
      for (const layer of style.layers) {
        if ("source" in layer && layer.source)
          expect(style.sources, layer.id).toHaveProperty(layer.source);
      }
    }
  });

  it("leaves the tile layers out, and keeps the rest, when there is no tile source", () => {
    const style = buildMapStyle({ theme: "light", lang: "uz" });
    expect(style.sources).not.toHaveProperty(SOURCES.tiles);
    const ids = style.layers.map((layer) => layer.id);
    for (const id of ["land", "country-borders", LAYERS.routes, LAYERS.placeLabels])
      expect(ids).toContain(id);
    expect(ids).not.toContain("roads-main");
  });

  it("builds the route sources with line metrics, which the direction gradient needs", () => {
    const style = buildMapStyle({ theme: "dark", lang: "ru" });
    expect(style.sources[SOURCES.routes]).toMatchObject({ type: "geojson", lineMetrics: true });
  });

  it("takes every colour from the design tokens, so the map cannot drift from the interface", () => {
    for (const theme of themeNames) {
      const allowed = new Set<string>();
      for (const name of colorNames) {
        const hex = palettes[theme][name];
        allowed.add(hex);
        for (const alpha of [0.35, 0.45, 0.5, 1]) allowed.add(withAlpha(hex, alpha));
      }
      const text = JSON.stringify(
        buildMapStyle({ theme, lang: "en", tilesUrl: OPENFREEMAP_URL }).layers,
      );
      const used = [...text.matchAll(/"(#[0-9a-fA-F]{3,8}|rgba?\([^"]*\))"/g)].map(
        (m) => m[1] ?? "",
      );
      expect(used.length).toBeGreaterThan(10);
      for (const color of used) expect(allowed.has(color), `${theme}: ${color}`).toBe(true);
    }
  });

  it("uses different land and sea in light and dark", () => {
    const light = JSON.stringify(buildMapStyle({ theme: "light", lang: "uz" }).layers);
    const dark = JSON.stringify(buildMapStyle({ theme: "dark", lang: "uz" }).layers);
    expect(light).toContain(palettes.light.mapSea);
    expect(dark).toContain(palettes.dark.mapSea);
    expect(light).not.toContain(palettes.dark.mapSea);
  });

  it("puts the labels in the language asked for", () => {
    const text = (lang: "uz" | "ru" | "en") =>
      JSON.stringify(buildMapStyle({ theme: "light", lang, tilesUrl: OPENFREEMAP_URL }).layers);
    expect(text("ru")).toContain("name:ru");
    expect(text("en")).toContain("name:en");
    expect(text("uz")).toContain("name:uz");
    expect(text("uz")).not.toContain("name:ru");
  });
});

describe("glyphs", () => {
  const stacks = Object.values(FONTS).flat();

  it("has the files for every font stack the style names", () => {
    for (const theme of themeNames) {
      const style = buildMapStyle({ theme, lang: "uz", tilesUrl: OPENFREEMAP_URL });
      const named = new Set(
        [...JSON.stringify(style.layers).matchAll(/Onest [A-Za-z]+/g)].map((m) => m[0]),
      );
      expect(named.size).toBeGreaterThan(0);
      for (const name of named) expect(stacks, name).toContain(name);
    }
    for (const stack of stacks)
      expect(existsSync(`${publicDir}fonts/${stack}/0-255.pbf`), stack).toBe(true);
  });

  it("covers Latin, Latin Extended, Cyrillic and the modifier letters in every stack", () => {
    // Unicode blocks by glyph range of 256: 0 Latin, 256 Latin Extended-A, 512 modifier letters (oʻ gʻ),
    // 1024 Cyrillic, 8192 general punctuation (dash, quotes), 8448 letterlike (№).
    const ranges = ["0-255", "256-511", "512-767", "1024-1279", "8192-8447", "8448-8703"];
    for (const stack of stacks) {
      const files = readdirSync(`${publicDir}fonts/${stack}`);
      for (const range of ranges) expect(files, `${stack} ${range}`).toContain(`${range}.pbf`);
    }
  });

  it("ships no empty glyph files", () => {
    for (const stack of stacks) {
      for (const file of readdirSync(`${publicDir}fonts/${stack}`)) {
        expect(
          readFileSync(`${publicDir}fonts/${stack}/${file}`).length,
          `${stack} ${file}`,
        ).toBeGreaterThan(100);
      }
    }
  });
});

describe("bundled outline", () => {
  const countries = JSON.parse(readFileSync(`${publicDir}countries.json`, "utf8")) as {
    features: { properties: { code: string; uz: boolean } }[];
  };

  it("contains Uzbekistan, flagged, and its neighbours", () => {
    const codes = countries.features.map((f) => f.properties.code);
    for (const code of ["UZ", "KZ", "KG", "TJ", "TM", "AF"]) expect(codes).toContain(code);
    expect(countries.features.filter((f) => f.properties.uz).map((f) => f.properties.code)).toEqual(
      ["UZ"],
    );
  });
});

describe("places", () => {
  const layer = (style: ReturnType<typeof buildMapStyle>, id: string) =>
    style.layers.find((item) => item.id === id);

  it("always draws regional centres and draws the smaller places only when zoomed in", () => {
    const style = buildMapStyle({ theme: "light", lang: "uz" });
    expect(layer(style, LAYERS.placeLabels)).not.toHaveProperty("minzoom", MINOR_PLACES_ZOOM);
    expect(layer(style, `${LAYERS.placeLabels}-minor`)).toMatchObject({
      minzoom: MINOR_PLACES_ZOOM,
    });
    expect(layer(style, `${LAYERS.placeDots}-minor`)).toMatchObject({ minzoom: MINOR_PLACES_ZOOM });
  });

  it("steps the ends of the open route aside, so they are not named twice", () => {
    const none = JSON.stringify(placeFilters([]));
    const some = JSON.stringify(placeFilters(["tashkent", "samarkand"]));
    expect(none).toContain('["literal",[]]');
    expect(some).toContain('["literal",["tashkent","samarkand"]]');
    expect(placeFilters(["a"]).centres[0]).toBe("all");
    expect(placeFilters(["a"]).minor[0]).toBe("all");
  });

  it("names the two ends of the open route in a layer of their own", () => {
    const style = buildMapStyle({ theme: "dark", lang: "en" });
    expect(layer(style, LAYERS.endLabels)).toMatchObject({
      type: "symbol",
      source: SOURCES.ends,
    });
  });
});
