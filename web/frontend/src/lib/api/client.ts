import createClient from "openapi-fetch";

import { API_BASE } from "./base";
import type { components, paths } from "./schema";

// Relative URLs unless VITE_API_BASE_URL is set (see base.ts): the Vite dev server proxies
// /api, and so does a reverse proxy, so the browser then only talks to its own origin.
export const api = createClient<paths>({ baseUrl: API_BASE });

export type Health = components["schemas"]["Health"];
