import { afterEach, describe, expect, it, vi } from "vitest";

import { normalizeApiBase } from "./base";

describe("normalizeApiBase", () => {
  it("means the same origin when it is not set", () => {
    expect(normalizeApiBase(undefined)).toBe("");
    expect(normalizeApiBase("")).toBe("");
    expect(normalizeApiBase("   ")).toBe("");
  });

  it("keeps the address of the server and drops a trailing slash", () => {
    expect(normalizeApiBase("https://api.example.com")).toBe("https://api.example.com");
    expect(normalizeApiBase("https://api.example.com/")).toBe("https://api.example.com");
    expect(normalizeApiBase(" http://localhost:8100 ")).toBe("http://localhost:8100");
  });

  it("refuses what would send requests to the wrong place", () => {
    expect(() => normalizeApiBase("api.example.com")).toThrow(/not a URL/);
    expect(() => normalizeApiBase("ftp://api.example.com")).toThrow(/https/);
    expect(() => normalizeApiBase("https://api.example.com/v1")).toThrow(/no path/);
    expect(() => normalizeApiBase("https://api.example.com/?x=1")).toThrow(/no path/);
  });
});

describe("apiUrl", () => {
  afterEach(() => {
    vi.unstubAllEnvs();
    vi.resetModules();
  });

  it("is a relative path when no base is set", async () => {
    vi.stubEnv("VITE_API_BASE_URL", "");
    vi.resetModules();
    const { apiUrl } = await import("./base");
    expect(apiUrl("/api/v1/loads/stream")).toBe("/api/v1/loads/stream");
  });

  it("starts with the API's address when one is set", async () => {
    vi.stubEnv("VITE_API_BASE_URL", "https://api.example.com/");
    vi.resetModules();
    const { apiUrl } = await import("./base");
    expect(apiUrl("/api/v1/loads/stream")).toBe("https://api.example.com/api/v1/loads/stream");
  });
});
