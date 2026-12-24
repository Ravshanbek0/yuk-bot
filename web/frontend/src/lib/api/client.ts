import createClient from "openapi-fetch";

import type { components, paths } from "./schema";

// Relative URLs: the Vite dev server proxies /api, and so will the production reverse
// proxy, so the browser only ever talks to its own origin.
export const api = createClient<paths>({ baseUrl: "" });

export type Health = components["schemas"]["Health"];
