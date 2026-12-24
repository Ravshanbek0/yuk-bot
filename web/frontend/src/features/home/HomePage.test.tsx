import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { createTranslator } from "../../i18n/translate";
import { LOAD_A } from "../../test/fixtures";
import { must } from "../../test/must";
import { renderPage, serveFixtures } from "../../test/render";
import type { MapViewProps } from "../map/MapView";
import { HomePage } from "./HomePage";

vi.mock("../../lib/api/client", () => ({ api: { GET: vi.fn() } }));

// MapLibre needs WebGL, which jsdom does not have; what the page tells the map is what is tested.
vi.mock("../map/LazyMap", () => ({
  LazyMap: (props: MapViewProps) => (
    <div
      role="application"
      aria-label="map"
      data-routes={String(props.routes.length)}
      data-selected={props.selectedRouteId ?? ""}
    >
      <button
        type="button"
        onClick={() => {
          props.onSelectRoute?.("tashkent>samarkand");
        }}
      >
        pick route
      </button>
    </div>
  ),
}));

const t = createTranslator("uz");
const url = () => screen.getByTestId("url").textContent;
const map = () => screen.getByRole("application", { name: "map" });

beforeEach(() => {
  serveFixtures();
});

describe("HomePage", () => {
  it("shows the same loads on the list and on the map, and the counters", async () => {
    renderPage(<HomePage />);

    expect(await screen.findAllByRole("option")).toHaveLength(3);
    await waitFor(() => {
      expect(map()).toHaveAttribute("data-routes", "3");
    });
    expect(screen.getByText(t("badge.demo"))).toBeInTheDocument();
  });

  it("reads the filters from the URL, narrows list and map together, and a chip removes one", async () => {
    renderPage(<HomePage />, { url: "/?origin=samarkand" });

    await waitFor(() => {
      expect(screen.getAllByRole("option")).toHaveLength(1);
    });
    await waitFor(() => {
      expect(map()).toHaveAttribute("data-routes", "1");
    });

    const chips = screen.getByRole("list", { name: t("filters.active") });
    fireEvent.click(within(chips).getByRole("button", { name: /Samarqand/ }));

    expect(url()).toBe("/");
    await waitFor(() => {
      expect(screen.getAllByRole("option")).toHaveLength(3);
    });
  });

  it("opens a load into the URL and the map's highlight, and closes it with a second press", async () => {
    renderPage(<HomePage />);
    const [first] = await screen.findAllByRole("option");
    fireEvent.click(must(first, "card"));

    expect(url()).toBe(`/?load=${LOAD_A.public_id}`);
    await waitFor(() => {
      expect(map()).toHaveAttribute("data-selected", "tashkent>samarkand");
    });

    fireEvent.click(must(screen.getAllByRole("option")[0], "card"));
    expect(url()).toBe("/");
  });

  it("picking a route on the map narrows the list to it, and the banner leaves it", async () => {
    renderPage(<HomePage />);
    await screen.findAllByRole("option");
    fireEvent.click(screen.getByRole("button", { name: "pick route" }));

    expect(url()).toBe("/?route=tashkent~samarkand");
    await waitFor(() => {
      expect(screen.getAllByRole("option")).toHaveLength(1);
    });

    fireEvent.click(screen.getByRole("button", { name: t("list.routeClear") }));
    expect(url()).toBe("/");
    await waitFor(() => {
      expect(screen.getAllByRole("option")).toHaveLength(3);
    });
  });

  it("opens a load from a shared link even when it is not in the list, and says so when it is gone", async () => {
    renderPage(<HomePage />, { url: "/?load=99999999-9999-4999-8999-999999999999" });
    expect(await screen.findByText(t("list.linkedMissing"))).toBeInTheDocument();
  });

  it("opens the command palette with Ctrl+K and lists the busiest routes", async () => {
    renderPage(<HomePage />);
    await screen.findAllByRole("option");
    fireEvent.keyDown(window, { key: "k", ctrlKey: true });

    const dialog = await screen.findByRole("dialog", { name: t("palette.title") });
    expect(await within(dialog).findByText(/Toshkent → Samarqand/)).toBeInTheDocument();

    fireEvent.click(within(dialog).getByText(/Toshkent → Samarqand/));
    expect(url()).toBe("/?route=tashkent~samarkand");
  });
});
