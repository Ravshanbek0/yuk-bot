import { OPENFREEMAP_URL } from "./style";

const configured = import.meta.env.VITE_TILES_URL;

/** The tile source the product map uses; `undefined` means the tile-less map. */
export const tilesUrl: string | undefined =
  configured === "none" ? undefined : (configured ?? OPENFREEMAP_URL);
