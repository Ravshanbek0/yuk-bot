import process from "node:process";

import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

// In development the browser talks only to the Vite server; /api is forwarded to the
// backend, so there is no CORS in development and the code uses relative URLs, as it
// will behind the production reverse proxy.
const apiTarget = process.env.VITE_API_PROXY_TARGET ?? "http://localhost:8100";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    port: 5180,
    strictPort: true,
    proxy: { "/api": { target: apiTarget, changeOrigin: true } },
    // Docker Desktop on Windows does not deliver file-change events to bind mounts.
    watch: process.env.VITE_USE_POLLING === "true" ? { usePolling: true } : {},
  },
  test: {
    environment: "jsdom",
    setupFiles: ["./src/test/setup.ts"],
  },
});
