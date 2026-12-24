// Converts shared/geo.js (Natural Earth outlines cut to Central Asia, made by build_map.mjs) into the
// GeoJSON file the real map uses: web/frontend/public/map/countries.json.
// Natural Earth is public domain. Run: node export_geojson.mjs
import fs from "node:fs";
import vm from "node:vm";

const source = fs.readFileSync(new URL("../shared/geo.js", import.meta.url), "utf8");
const sandbox = { window: {} };
vm.runInNewContext(source, sandbox);
const { countries } = sandbox.window.GEO;

const close = (ring) => {
  const first = ring[0];
  const last = ring[ring.length - 1];
  return first[0] === last[0] && first[1] === last[1] ? ring : [...ring, first];
};

const features = Object.entries(countries).map(([code, polygons]) => ({
  type: "Feature",
  properties: { code, uz: code === "UZ" },
  geometry: { type: "MultiPolygon", coordinates: polygons.map((polygon) => polygon.map(close)) },
}));

const out = new URL("../../../web/frontend/public/map/countries.json", import.meta.url);
fs.mkdirSync(new URL(".", out), { recursive: true });
fs.writeFileSync(out, JSON.stringify({ type: "FeatureCollection", features }));
console.log("features:", features.map((f) => f.properties.code).join(" "), fs.statSync(out).size, "bytes");
