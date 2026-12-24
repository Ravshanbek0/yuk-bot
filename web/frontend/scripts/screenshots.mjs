// Screenshots of the home page for the design critique loop (brief 6.7): four widths, two themes,
// the states that matter. Alongside the pictures it writes report.json with what can be measured:
// horizontal overflow, text clipped by a box, touch targets under 44 px, console errors.
//
//   node scripts/screenshots.mjs <output folder> [only]
//
// `only` keeps the shots whose name contains it, e.g. "360-dark" or "palette". It needs the dev
// server (the map is reached through `window.__lfmMap`, which exists only there) and the live API
// behind it. It drives the Edge or Chrome that is already installed; nothing is downloaded.

import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";

import { chromium } from "playwright-core";

const BASE = process.env.BASE_URL ?? "http://localhost:5180";
const CHANNEL = process.env.BROWSER_CHANNEL ?? "msedge";
const out = process.argv[2];
const only = process.argv[3] ?? "";
if (!out) {
  console.error("usage: node scripts/screenshots.mjs <output folder> [only]");
  process.exit(2);
}
mkdirSync(out, { recursive: true });

const SIZES = [
  { name: "360", width: 360, height: 780, touch: true },
  { name: "768", width: 768, height: 1024, touch: true },
  { name: "1280", width: 1280, height: 800, touch: false },
  { name: "1920", width: 1920, height: 1080, touch: false },
];

async function settle(page, { map = true } = {}) {
  await page.waitForSelector('[role="option"], .nf', { timeout: 20_000 }).catch(() => undefined);
  if (map) {
    await page
      .waitForFunction(
        () => {
          const m = window.__lfmMap;
          return Boolean(m) && m.loaded() && !m.isMoving();
        },
        null,
        { timeout: 25_000 },
      )
      .catch(() => undefined);
  }
  await page.waitForTimeout(800);
}

async function open(page, path, options) {
  await page.goto(BASE + path, { waitUntil: "domcontentloaded" });
  await settle(page, options);
}

const filtersButton = (page) => page.getByRole("button", { name: /Filtrlar|Фильтры/ }).first();

const STATES = [
  { id: "home", run: (page) => open(page, "/") },
  {
    id: "selected",
    run: async (page) => {
      await open(page, "/");
      await page.locator('[role="option"]').first().click();
      await page.waitForTimeout(1300);
    },
  },
  {
    id: "filters",
    run: async (page, size) => {
      await open(page, "/");
      // On the wide layout the filters are a rail that is always open: there is no button.
      if (size.width < 1700) await filtersButton(page).click();
      await page.waitForTimeout(600);
    },
  },
  {
    id: "palette",
    run: async (page, size) => {
      await open(page, "/");
      if (size.touch) await page.getByRole("button", { name: /Qidirish|Поиск/ }).click();
      else await page.keyboard.press("Control+K");
      await page.keyboard.type("tosh", { delay: 30 });
      await page.waitForTimeout(900);
    },
  },
  { id: "route", run: (page) => open(page, "/?route=tashkent~samarkand") },
  { id: "empty", run: (page) => open(page, "/?weight_min=60") },
  { id: "notfound", run: (page) => open(page, "/nowhere", { map: false }) },
  {
    id: "sheet-peek",
    only: "360",
    run: async (page) => {
      await open(page, "/");
      const handle = page.locator(".sheet__handle");
      await handle.focus();
      await page.keyboard.press("ArrowDown");
      await page.waitForTimeout(1100);
    },
  },
  {
    id: "sheet-full",
    only: "360",
    run: async (page) => {
      await open(page, "/");
      const handle = page.locator(".sheet__handle");
      await handle.focus();
      await page.keyboard.press("ArrowUp");
      await page.waitForTimeout(1000);
    },
  },
];

const RUSSIAN = ["home", "selected", "filters"];

function measure() {
  const overflow = document.documentElement.scrollWidth - window.innerWidth;
  const small = new Map();
  const selector = 'button, a[href], input, select, [role="option"], [role="radio"], summary';
  for (const el of document.querySelectorAll(selector)) {
    const r = el.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) continue;
    if (r.bottom <= 0 || r.top >= window.innerHeight) continue;
    if (el.closest("[inert]") || getComputedStyle(el).visibility === "hidden") continue;
    if (r.width >= 44 && r.height >= 44) continue;
    const label = (el.getAttribute("aria-label") ?? el.textContent ?? "").trim().slice(0, 40);
    small.set(`${el.tagName}|${label}`, {
      tag: el.tagName,
      label,
      width: Math.round(r.width),
      height: Math.round(r.height),
    });
  }
  // Text cut off by a box that hides its overflow (not by an ellipsis, which is deliberate). The
  // page-level overflow above cannot see this: the clipping box swallows it.
  const clipped = new Map();
  for (const el of document.body.querySelectorAll("*")) {
    if (el.scrollWidth <= el.clientWidth + 1 || el.clientWidth === 0) continue;
    const style = getComputedStyle(el);
    if (!["hidden", "clip"].includes(style.overflowX) || style.textOverflow === "ellipsis")
      continue;
    const r = el.getBoundingClientRect();
    if (r.bottom <= 0 || r.top >= window.innerHeight || style.visibility === "hidden") continue;
    if (el.closest("[inert]") || el.classList.contains("sr-only")) continue; // hidden on purpose
    const label = (el.className?.toString() || el.tagName).slice(0, 60);
    clipped.set(label, {
      element: label,
      scrollWidth: el.scrollWidth,
      clientWidth: el.clientWidth,
    });
  }
  return { overflow, small: [...small.values()], clipped: [...clipped.values()] };
}

const browser = await chromium.launch({ channel: CHANNEL });
// A run limited by `only` updates the entries it redoes and keeps the others.
const reportPath = join(out, "report.json");
const report = (
  only && existsSync(reportPath) ? JSON.parse(readFileSync(reportPath, "utf8")) : []
).filter((entry) => !entry.name.includes(only));
let count = 0;

for (const size of SIZES) {
  for (const theme of ["light", "dark"]) {
    for (const lang of ["uz", "ru"]) {
      if (lang === "ru" && theme === "dark") continue;
      const context = await browser.newContext({
        viewport: { width: size.width, height: size.height },
        isMobile: size.touch,
        hasTouch: size.touch,
        deviceScaleFactor: 1,
        colorScheme: theme,
        reducedMotion: "no-preference",
      });
      await context.addInitScript(
        ([t, l]) => {
          localStorage.setItem("lfm-theme", t);
          localStorage.setItem("lfm-lang", l);
        },
        [theme, lang],
      );
      for (const state of STATES) {
        if (state.only && state.only !== size.name) continue;
        if (lang === "ru" && !RUSSIAN.includes(state.id)) continue;
        const name = `${size.name}-${theme}-${lang === "ru" ? "ru-" : ""}${state.id}`;
        if (!name.includes(only)) continue;
        const page = await context.newPage();
        const errors = [];
        page.on("console", (message) => {
          if (message.type() === "error") errors.push(message.text().slice(0, 200));
        });
        page.on("pageerror", (error) => errors.push(String(error).slice(0, 200)));
        try {
          await state.run(page, size);
          await page.screenshot({ path: join(out, `${name}.png`) });
          const measured = await page.evaluate(measure);
          report.push({ name, ...measured, errors });
          count += 1;
          console.log(
            `${name}  overflow=${String(measured.overflow)}  clipped=${String(measured.clipped.length)}  small=${String(measured.small.length)}  errors=${String(errors.length)}`,
          );
        } catch (error) {
          report.push({ name, failed: String(error).slice(0, 300), errors });
          console.log(`${name}  FAILED ${String(error).slice(0, 120)}`);
        }
        await page.close();
      }
      await context.close();
    }
  }
}

await browser.close();
writeFileSync(join(out, "report.json"), JSON.stringify(report, null, 2));
console.log(`${String(count)} screenshots in ${out}`);
