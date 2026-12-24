// The design system, as data. This file is the only place a colour, a size or a duration is
// decided. `npm run tokens` turns it into `tokens.css` (CSS variables and the Tailwind theme),
// the map style reads the same palettes, and a test fails when the generated file is stale or a
// palette stops meeting WCAG AA. Nothing in the UI may use a value that is not named here.
//
// Direction B, "waybill": warm paper, ink, and one vermilion stamp. The accent means exactly two
// things: something is live, and this is the primary action. Dark is not an inversion: it is the
// same paper under a lamp, so surfaces get lighter as they rise and the stamp is brightened to
// keep its contrast on a dark ground.

export const colorNames = [
  // surfaces
  "paper", // the page
  "sheet", // a waybill, a panel, anything that rests on the page
  // text
  "ink",
  "ink2",
  "ink3",
  // lines
  "rule", // hairline between items
  "rule2", // outline of a resting card
  "edge", // boundary of an interactive control: at least 3:1 on both surfaces
  // the one accent
  "stamp",
  "stampFg", // text and icons on a filled stamp
  "stampSoft", // faint tint behind live or selected things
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
    paper: "#f1ece0",
    sheet: "#fbf8f1",
    ink: "#1c1a16",
    ink2: "#4a463c",
    ink3: "#635e50",
    rule: "#ddd5c3",
    rule2: "#b7ad95",
    edge: "#857c66",
    stamp: "#b53a16",
    stampFg: "#fffaf2",
    stampSoft: "#f0ddd0",
    ok: "#2b6538",
    okSoft: "#dfe8d6",
    warn: "#7d5200",
    warnSoft: "#f0e3c0",
    danger: "#9b1c31",
    dangerSoft: "#f1d9d6",
    mapSea: "#d5ddda",
    mapLand: "#f8f4e8",
    mapLandOther: "#e6dfcd",
    mapBorder: "#8f8671",
    mapRegion: "#b7ad95",
    mapRoad: "#c9bfa5",
    mapRoadCasing: "#f8f4e8",
    mapRiver: "#bccdcc",
  },
  dark: {
    paper: "#14120e",
    sheet: "#1d1a15",
    ink: "#efe9db",
    ink2: "#c2bba8",
    ink3: "#9b9482",
    rule: "#2d2921",
    rule2: "#4a443a",
    edge: "#857e6c",
    stamp: "#f0714a",
    stampFg: "#14120e",
    stampSoft: "#3b241a",
    ok: "#84c694",
    okSoft: "#1f2d22",
    warn: "#e3b658",
    warnSoft: "#33280f",
    danger: "#f08a99",
    dangerSoft: "#38191f",
    mapSea: "#0d1113",
    mapLand: "#27231b",
    mapLandOther: "#1b1914",
    mapBorder: "#756d59",
    mapRegion: "#4a443a",
    mapRoad: "#443e32",
    mapRoadCasing: "#27231b",
    mapRiver: "#1a2529",
  },
};

// Text and boundary pairs that must hold on both themes. The tests walk this list; the /design
// page prints the same ratios. A pair is (foreground, background, minimum ratio).
export const contrastPairs: readonly (readonly [ColorName, ColorName, number, string])[] = [
  ["ink", "paper", 4.5, "body text on the page"],
  ["ink", "sheet", 4.5, "body text on a waybill"],
  ["ink2", "paper", 4.5, "secondary text on the page"],
  ["ink2", "sheet", 4.5, "secondary text on a waybill"],
  ["ink3", "paper", 4.5, "tertiary text on the page"],
  ["ink3", "sheet", 4.5, "tertiary text on a waybill"],
  ["stamp", "paper", 4.5, "stamp text on the page"],
  ["stamp", "sheet", 4.5, "stamp text on a waybill"],
  ["stampFg", "stamp", 4.5, "label on a filled stamp"],
  ["sheet", "ink", 4.5, "label on the primary button"],
  ["paper", "ink", 4.5, "label on the primary button, page tone"],
  ["ok", "sheet", 4.5, "ok text"],
  ["warn", "sheet", 4.5, "warning text"],
  ["danger", "sheet", 4.5, "error text"],
  ["ink", "okSoft", 4.5, "text on an ok banner"],
  ["ink", "warnSoft", 4.5, "text on a warning banner"],
  ["ink", "dangerSoft", 4.5, "text on an error banner"],
  ["ink", "stampSoft", 4.5, "text on a selected or live tint"],
  ["edge", "paper", 3, "control boundary on the page"],
  ["edge", "sheet", 3, "control boundary on a waybill"],
  ["stamp", "paper", 3, "focus ring and live dot on the page"],
  ["stamp", "sheet", 3, "focus ring and live dot on a waybill"],
  ["ok", "okSoft", 3, "ok icon on its banner"],
  ["warn", "warnSoft", 3, "warning icon on its banner"],
  ["danger", "dangerSoft", 3, "error icon on its banner"],
  ["ink2", "mapLand", 4.5, "place label on land"],
  ["ink", "mapLand", 4.5, "hub label on land"],
  ["ink3", "mapLandOther", 4.5, "foreign label on foreign land"],
  ["mapBorder", "mapLand", 3, "border against land"],
];

export const fonts = {
  serif: "'Source Serif 4 Variable', Georgia, 'Times New Roman', serif",
  mono: "'Source Code Pro Variable', ui-monospace, Consolas, 'Courier New', monospace",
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
  label: "0.1em",
  stamp: "0.18em",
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

// Waybills are paper: corners are barely rounded. Nothing is larger than 4 px except a dot.
export const radius = { none: "0px", sm: "2px", md: "4px", round: "999px" } as const;

export const borderWidth = { hair: "1px", strong: "1.5px", heavy: "2px" } as const;

// Borders carry structure; only a floating layer gets a shadow.
export const shadows: Record<ThemeName, { popover: string }> = {
  light: { popover: "0 1px 0 rgb(28 26 22 / 0.28), 0 8px 24px rgb(28 26 22 / 0.16)" },
  dark: { popover: "0 1px 0 rgb(0 0 0 / 0.6), 0 8px 24px rgb(0 0 0 / 0.5)" },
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

export const iconStroke = 1.5;
