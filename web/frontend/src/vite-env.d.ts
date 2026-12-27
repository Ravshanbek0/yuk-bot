/// <reference types="vite/client" />

interface ImportMetaEnv {
  /**
   * TileJSON URL of the vector tile set under the map. Unset: OpenFreeMap. "none": no tiles, the
   * map shows the bundled outline, routes and places only.
   */
  readonly VITE_TILES_URL?: string;
  /**
   * Address of the API server, e.g. https://api.example.com, when the site and the API are on
   * different hosts. Unset: the same origin, with /api proxied (development, a reverse proxy).
   */
  readonly VITE_API_BASE_URL?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
