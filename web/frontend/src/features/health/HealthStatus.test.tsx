import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { api, type Health } from "../../lib/api/client";
import { HealthStatus } from "./HealthStatus";

vi.mock("../../lib/api/client", () => ({ api: { GET: vi.fn() } }));

const get = vi.mocked(api.GET);

function respondWith(status: number, body: Health) {
  const response = new Response(null, { status });
  get.mockResolvedValue(status < 400 ? { data: body, response } : { error: body, response });
}

function renderStatus() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  render(
    <QueryClientProvider client={client}>
      <HealthStatus />
    </QueryClientProvider>,
  );
}

describe("HealthStatus", () => {
  beforeEach(() => {
    get.mockReset();
  });

  it("shows the report when every dependency is up", async () => {
    respondWith(200, { status: "ok", database: "ok", redis: "ok", data_source: "demo" });

    renderStatus();

    expect(await screen.findByText("Status: ok")).toBeInTheDocument();
    expect(screen.getByText("demo")).toBeInTheDocument();
  });

  it("still shows the report when the API answers 503 with a degraded one", async () => {
    respondWith(503, { status: "degraded", database: "ok", redis: "down", data_source: "demo" });

    renderStatus();

    expect(await screen.findByText("Status: degraded")).toBeInTheDocument();
    expect(screen.getByText("down")).toBeInTheDocument();
  });

  it("says the API is unreachable when the request fails", async () => {
    get.mockRejectedValue(new TypeError("Failed to fetch"));

    renderStatus();

    expect(await screen.findByRole("alert")).toHaveTextContent("The API is not reachable.");
  });
});
