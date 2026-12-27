// Where the API lives.
//
// Unset (development, and any host that proxies /api): relative URLs, so the browser talks only
// to its own origin. Set to the API's address when the site is a static host in front of an API
// on another one: then the API must list this site's origin in CORS_ALLOWED_ORIGINS.

/** The base address from VITE_API_BASE_URL, without a trailing slash; "" means the same origin. */
export function normalizeApiBase(raw: string | undefined): string {
  const value = (raw ?? "").trim();
  if (value === "") return "";
  let url: URL;
  try {
    url = new URL(value);
  } catch {
    throw new Error(`VITE_API_BASE_URL is not a URL: ${value}`);
  }
  if (url.protocol !== "https:" && url.protocol !== "http:") {
    throw new Error(`VITE_API_BASE_URL must start with https:// (or http://): ${value}`);
  }
  if (url.search || url.hash || (url.pathname !== "/" && url.pathname !== "")) {
    throw new Error(`VITE_API_BASE_URL is the address of the server only, no path: ${value}`);
  }
  return url.origin;
}

export const API_BASE = normalizeApiBase(import.meta.env.VITE_API_BASE_URL);

/** A path such as "/api/v1/loads/stream" on the API. */
export function apiUrl(path: string): string {
  return `${API_BASE}${path}`;
}
