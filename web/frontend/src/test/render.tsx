// Rendering the real providers around a page, and an API that answers from fixtures.

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render } from "@testing-library/react";
import type { ReactElement } from "react";
import { MemoryRouter, useLocation } from "react-router";
import { vi } from "vitest";

import { ThemeProvider } from "../design/ThemeProvider";
import { I18nProvider } from "../i18n/I18nProvider";
import type { Lang } from "../i18n/translate";
import { api } from "../lib/api/client";
import type { Load } from "../lib/domain";
import { ToastProvider } from "../ui/ToastProvider";
import {
  LOAD_A,
  LOAD_B,
  LOAD_C,
  MAP,
  OVERVIEW,
  SUGGESTIONS,
  samarkand,
  tashkent,
} from "./fixtures";

/** The URL the router is at, so a test can read what the page wrote there. */
export function LocationProbe() {
  const location = useLocation();
  return <output data-testid="url">{location.pathname + location.search}</output>;
}

interface PageOptions {
  url?: string;
  lang?: Lang;
}

export function renderPage(ui: ReactElement, { url = "/", lang = "uz" }: PageOptions = {}) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <ThemeProvider>
      <I18nProvider initialLang={lang} scoped>
        <ToastProvider>
          <QueryClientProvider client={client}>
            <MemoryRouter initialEntries={[url]}>
              {ui}
              <LocationProbe />
            </MemoryRouter>
          </QueryClientProvider>
        </ToastProvider>
      </I18nProvider>
    </ThemeProvider>,
  );
}

const LOADS: Load[] = [LOAD_A, LOAD_B, LOAD_C];

interface RequestInit {
  params?: { query?: Record<string, string | undefined>; path?: Record<string, string> };
}
type Get = (path: string, init?: RequestInit) => Promise<unknown>;

function reply(status: number, body: unknown) {
  const response = new Response(null, { status });
  return Promise.resolve(status < 400 ? { data: body, response } : { error: body, response });
}

const notFound = (message: string) =>
  reply(404, { error: { code: "not_found", message, details: null } });

/**
 * Makes `api.GET` answer like the server would for the fixtures. The test file must have replaced
 * the client first: `vi.mock("…/lib/api/client", () => ({ api: { GET: vi.fn() } }))`.
 */
export function serveFixtures({ loads = LOADS }: { loads?: Load[] } = {}) {
  const get = vi.mocked(api.GET as unknown as Get);
  get.mockImplementation((path, init) => {
    const query = init?.params?.query ?? {};
    const only = (list: Load[]) =>
      list.filter(
        (load) =>
          (query.origin === undefined || load.origin.slug === query.origin) &&
          (query.destination === undefined || load.destination.slug === query.destination),
      );
    switch (path) {
      case "/api/v1/loads/map": {
        const shown = only(loads);
        return reply(200, {
          ...MAP,
          total_loads: shown.length,
          routes: MAP.routes.filter((route) =>
            shown.some(
              (load) =>
                load.origin.slug === route.origin && load.destination.slug === route.destination,
            ),
          ),
        });
      }
      case "/api/v1/loads":
        return reply(200, { results: only(loads), next_cursor: null });
      case "/api/v1/loads/{public_id}": {
        const found = loads.find((load) => load.public_id === init?.params?.path?.public_id);
        return found ? reply(200, found) : notFound("No such load");
      }
      case "/api/v1/stats/overview":
        return reply(200, OVERVIEW);
      case "/api/v1/stats/routes":
        return reply(200, {
          data_source: "demo",
          is_demo: true,
          generated_at: "2026-12-24T10:50:00Z",
          window_days: 30,
          routes: [{ origin: tashkent, destination: samarkand, loads: 261, prices: [] }],
        });
      case "/api/v1/locations": {
        const q = (query.q ?? "").toLowerCase();
        return reply(
          200,
          SUGGESTIONS.filter((s) => s.name_uz.toLowerCase().startsWith(q.slice(0, 3))),
        );
      }
      default:
        return notFound(path);
    }
  });
}
