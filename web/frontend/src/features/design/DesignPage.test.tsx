import { render, screen, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, describe, expect, it, vi } from "vitest";

import { ThemeProvider } from "../../design/ThemeProvider";
import { I18nProvider } from "../../i18n/I18nProvider";
import { ToastProvider } from "../../ui/ToastProvider";
import { DesignPage } from "./DesignPage";
import { fixtures } from "./fixtures";

// MapLibre needs WebGL, which jsdom does not have; the map itself is checked in the browser.
vi.mock("../map/LazyMap", () => ({ LazyMap: () => <div data-testid="map" /> }));

function renderPage() {
  return render(
    <MemoryRouter>
      <ThemeProvider initialTheme="light">
        <I18nProvider initialLang="uz">
          <ToastProvider>
            <DesignPage />
          </ToastProvider>
        </I18nProvider>
      </ThemeProvider>
    </MemoryRouter>,
  );
}

describe("/design", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders every section, with no React warnings (duplicate keys, bad props)", () => {
    const errors = vi.spyOn(console, "error").mockImplementation(() => undefined);
    renderPage();
    for (const name of [
      "Principles",
      "Colour",
      "Type",
      "Space, shape, motion",
      "Controls",
      "Status and feedback",
      "The load card",
      "Map",
      "Stress tests",
    ]) {
      expect(screen.getByRole("heading", { level: 2, name })).toBeInTheDocument();
    }
    expect(errors).not.toHaveBeenCalled();
  });

  it("links to every section from the top bar", () => {
    renderPage();
    const nav = screen.getByRole("navigation", { name: "Sections" });
    for (const link of within(nav).getAllByRole("link")) {
      const id = link.getAttribute("href")?.slice(1) ?? "";
      expect(document.getElementById(id), id).not.toBeNull();
    }
  });

  it("shows the measured contrast of every pair, all passing", () => {
    renderPage();
    expect(screen.getByRole("heading", { name: "Contrast, measured" })).toBeInTheDocument();
    expect(document.querySelectorAll(".ds-fail")).toHaveLength(0);
    expect(document.querySelectorAll(".ds-pass").length).toBeGreaterThan(50);
  });

  it("shows the load card in every state a card can have", () => {
    renderPage();
    for (const caption of [
      "rest",
      "hover",
      "focus",
      "selected: open",
      "fresh: just arrived",
      "skeleton",
      "no weight, truck or price",
      "price negotiable",
      "USD",
      "foreign origin",
      "expired",
      "closed",
    ]) {
      expect(
        screen.getAllByText(caption, { selector: ".ds-caption" }).length,
        caption,
      ).toBeGreaterThan(0);
    }
  });

  it("has a snapshot of real demo data for the offline fixtures", () => {
    expect(fixtures.loads.length).toBeGreaterThanOrEqual(10);
    expect(fixtures.routes.length).toBe(60);
    const slugs = new Set(fixtures.places.map((p) => p.slug));
    for (const r of fixtures.routes) {
      expect(slugs.has(r.origin)).toBe(true);
      expect(slugs.has(r.destination)).toBe(true);
    }
  });

  it("holds no personal data in the fixtures", () => {
    // Public ids are UUIDs, which are long digit runs by chance; take them out before looking.
    const text = JSON.stringify(fixtures).replace(
      /[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/g,
      "",
    );
    expect(text).not.toMatch(/\+\d{7,}/); // international phone numbers
    expect(text).not.toMatch(/\b\d{9,}\b/); // long digit runs: phone numbers, card numbers
    expect(text).not.toMatch(/@\w+/); // telegram usernames, emails
    expect(text).not.toMatch(/https?:\/\//);
  });
});
