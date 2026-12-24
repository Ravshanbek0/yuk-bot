/// <reference types="vite/client" />

interface ImportMetaEnv {
  /**
   * TileJSON URL of the vector tile set under the map. Unset: OpenFreeMap. "none": no tiles, the
   * map shows the bundled outline, routes and places only.
   */
  readonly VITE_TILES_URL?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
