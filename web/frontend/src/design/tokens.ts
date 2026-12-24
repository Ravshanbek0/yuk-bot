// The design system, as data. This file is the only place a colour, a size or a duration is
// decided. `npm run tokens` turns it into `tokens.css` (CSS variables and the Tailwind theme),
// the map style reads the same palettes, and a test fails when the generated file is stale or a
// palette stops meeting WCAG AA. Nothing in the UI may use a value that is not named here.
//
// Direction: calm and modern. A cool grey page with white cards, slate ink, one teal accent. The
// accent means exactly two things: something is live or selected, and this is the primary action.
// Dark is not an inversion: surfaces get lighter as they rise, and the accent is brightened to
// keep its contrast on a dark ground.

export const colorNames = [
  // surfaces
  "canvas", // the page
  "surface", // a card, a panel, anything that rests on the page
  // text
  "ink",
  "ink2",
  "ink3",
  // lines
  "rule", // hairline between items, and the outline of a resting card
  "rule2", // a stronger divider, a hover background
  "edge", // boundary of an interactive control: at least 3:1 on both surfaces
  // the one accent
  "accent",
  "accentFg", // text and icons on a filled accent
  "accentSoft", // faint tint behind live or selected things
  // states, never carried by colour alone: each comes with an icon or a word
  "ok",
  "okSoft",
  "warn",
  "warnSoft",
  "danger",
  "dangerSoft",
  // map
  "mapSea",
  "mapLand",
  "mapLandOther",
  "mapBorder",
  "mapRegion",
  "mapRoad",
  "mapRoadCasing",
  "mapRiver",
] as const;

export type ColorName = (typeof colorNames)[number];

/** The kebab-case form, as a CSS variable name and as a Tailwind colour: ink2 is --ink-2. */
export const kebab = (name: string) => name.replace(/([a-z])([A-Z0-9])/g, "$1-$2").toLowerCase();
export const colorVar = (name: ColorName) => `--${kebab(name)}`;
export type Palette = Record<ColorName, string>;
export type ThemeName = "light" | "dark";
export const themeNames: readonly ThemeName[] = ["light", "dark"];

export const palettes: Record<ThemeName, Palette> = {
  light: {
    canvas: "#f3f5f8",
    surface: "#ffffff",
    ink: "#0f172a",
    ink2: "#475569",
    ink3: "#5a6779",
    rule: "#e3e7ee",
    rule2: "#d2d8e2",
    edge: "#7b879a",
    accent: "#0f766e",
    accentFg: "#ffffff",
    accentSoft: "#dcf2ef",
    ok: "#157a3c",
    okSoft: "#e0f4e6",
    warn: "#9a5b00",
    warnSoft: "#fcefd0",
    danger: "#b42318",
    dangerSoft: "#fde7e4",
    mapSea: "#dbe5ef",
    mapLand: "#ffffff",
    mapLandOther: "#e8ecf1",
    mapBorder: "#7b879a",
    mapRegion: "#c3cbd7",
    mapRoad: "#d3d9e2",
    mapRoadCasing: "#ffffff",
    mapRiver: "#cfdfec",
  },
  dark: {
    canvas: "#0b1017",
    surface: "#141b24",
    ink: "#e8edf4",
    ink2: "#b3bfcd",
    ink3: "#8f9db0",
    rule: "#222c38",
    rule2: "#303c4b",
    edge: "#6b788b",
    accent: "#2dd4bf",
    accentFg: "#04201d",
    accentSoft: "#0f302d",
    ok: "#5fd38d",
    okSoft: "#132a1d",
    warn: "#f2b84b",
    warnSoft: "#2f2410",
    danger: "#ff8f84",
    dangerSoft: "#321816",
    mapSea: "#090d12",
    mapLand: "#1a232e",
    mapLandOther: "#10161e",
    mapBorder: "#6b788b",
    mapRegion: "#2e3a49",
    mapRoad: "#2a3441",
    mapRoadCasing: "#1a232e",
    mapRiver: "#14222f",
  },
};

// Text and boundary pairs that must hold on both themes. The tests walk this list; the /design
// page prints the same ratios. A pair is (foreground, background, minimum ratio).
export const contrastPairs: readonly (readonly [ColorName, ColorName, number, string])[] = [
  ["ink", "canvas", 4.5, "body text on the page"],
  ["ink", "surface", 4.5, "body text on a card"],
  ["ink2", "canvas", 4.5, "secondary text on the page"],
  ["ink2", "surface", 4.5, "secondary text on a card"],
  ["ink3", "canvas", 4.5, "tertiary text on the page"],
  ["ink3", "surface", 4.5, "tertiary text on a card"],
  ["accent", "canvas", 4.5, "accent text on the page"],
  ["accent", "surface", 4.5, "accent text on a card"],
  ["accentFg", "accent", 4.5, "label on a filled accent"],
  ["surface", "ink", 4.5, "label on the dark button"],
  ["canvas", "ink", 4.5, "label on the dark button, page tone"],
  ["ok", "surface", 4.5, "ok text"],
  ["warn", "surface", 4.5, "warning text"],
  ["danger", "surface", 4.5, "error text"],
  ["ink", "okSoft", 4.5, "text on an ok banner"],
  ["ink", "warnSoft", 4.5, "text on a warning banner"],
  ["ink", "dangerSoft", 4.5, "text on an error banner"],
  ["ink", "accentSoft", 4.5, "text on a selected or live tint"],
  ["accent", "accentSoft", 4.5, "accent text on its own tint"],
  ["edge", "canvas", 3, "control boundary on the page"],
  ["edge", "surface", 3, "control boundary on a card"],
  ["accent", "canvas", 3, "focus ring and live dot on the page"],
  ["accent", "surface", 3, "focus ring and live dot on a card"],
  ["ok", "okSoft", 4.5, "ok badge text"],
  ["warn", "warnSoft", 4.5, "warning badge text"],
  ["danger", "dangerSoft", 4.5, "error badge text"],
  ["ink2", "rule", 4.5, "neutral badge text"],
  ["ink2", "mapLand", 4.5, "place label on land"],
  ["ink", "mapLand", 4.5, "hub label on land"],
  ["ink3", "mapLandOther", 4.5, "foreign label on foreign land"],
  ["mapBorder", "mapLand", 3, "border against land"],
];

export const fonts = {
  sans: "'Onest Variable', system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif",
  mono: "ui-monospace, 'SF Mono', Consolas, 'Liberation Mono', monospace",
} as const;

export const fontWeights = {
  regular: 400,
  medium: 500,
  semibold: 600,
  strong: 650,
  bold: 700,
} as const;

// [size px, line height px]. Every step has an even line height on a 2 px grid; body is 15/22.
export const typeScale = {
  "2xs": [11, 16],
  xs: [12, 16],
  sm: [13, 18],
  base: [15, 22],
  md: [17, 24],
  lg: [20, 26],
  xl: [24, 30],
  "2xl": [30, 36],
  display: [40, 44],
} as const satisfies Record<string, readonly [number, number]>;

export const tracking = {
  tight: "-0.015em",
  normal: "0",
  label: "0.06em",
} as const;

export const space = {
  0: "0px",
  1: "4px",
  2: "8px",
  3: "12px",
  4: "16px",
  5: "20px",
  6: "24px",
  8: "32px",
  10: "40px",
  12: "48px",
  16: "64px",
} as const;

// Soft, not round: a control is 6 px, a card 10 px, a sheet or dialog 14 px. Only a dot is a circle.
export const radius = { none: "0px", sm: "6px", md: "10px", lg: "14px", round: "999px" } as const;

export const borderWidth = { hair: "1px", strong: "1.5px", heavy: "2px" } as const;

// A resting card has a hairline and the faintest shadow; a floating layer has a real one.
export const shadows: Record<ThemeName, { card: string; popover: string }> = {
  light: {
    card: "0 1px 2px rgb(15 23 42 / 0.05)",
    popover: "0 0 0 1px rgb(15 23 42 / 0.06), 0 12px 32px rgb(15 23 42 / 0.16)",
  },
  dark: {
    card: "0 1px 2px rgb(0 0 0 / 0.4)",
    popover: "0 0 0 1px rgb(255 255 255 / 0.06), 0 12px 32px rgb(0 0 0 / 0.55)",
  },
};

// Feedback 120 to 220 ms; map and layout up to 600 ms (the brief). All of it can be interrupted.
export const duration = { fast: 120, base: 180, slow: 220, map: 400, layout: 600 } as const;

export const easing = {
  standard: "cubic-bezier(0.2, 0, 0, 1)",
  enter: "cubic-bezier(0, 0, 0, 1)",
  exit: "cubic-bezier(0.3, 0, 1, 1)",
} as const;

export const zIndex = {
  base: 0,
  raised: 10,
  sticky: 20,
  overlay: 30,
  popover: 40,
  toast: 50,
} as const;

// The four layouts of the brief. They are separate layouts, not one that stretches.
export const breakpoints = { tablet: 768, desktop: 1280, wide: 1920 } as const;

export const target = { compact: "32px", touch: "44px" } as const;

export const iconStroke = 1.75;
