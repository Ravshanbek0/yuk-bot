// Routes are drawn as arcs, not straight lines, for two reasons: a straight line from Tashkent to
// Fergana would run over the mountains' labels and hide the places in between, and a pair of
// opposite routes (A to B and B to A) would lie exactly on top of each other. An arc always
// bends to the LEFT of the direction of travel, so the two directions part and the bend itself
// tells you which way the cargo goes.

export type LonLat = readonly [lon: number, lat: number];

const R = 6378137;
const DEG = Math.PI / 180;

function project([lon, lat]: LonLat): [number, number] {
  return [R * lon * DEG, R * Math.log(Math.tan(Math.PI / 4 + (lat * DEG) / 2))];
}

function unproject([x, y]: readonly [number, number]): [number, number] {
  return [x / R / DEG, (2 * Math.atan(Math.exp(y / R)) - Math.PI / 2) / DEG];
}

/**
 * Points of the arc from `from` to `to`, both ends included. `bend` is the height of the arc
 * as a fraction of the straight distance; the bend is computed on the Web Mercator plane the
 * map is drawn in, so it looks the same at every latitude.
 */
export function arcCoordinates(
  from: LonLat,
  to: LonLat,
  bend = 0.16,
  steps = 48,
): [number, number][] {
  const [x0, y0] = project(from);
  const [x1, y1] = project(to);
  const dx = x1 - x0;
  const dy = y1 - y0;
  // The left-hand normal of the direction of travel on a plane with y pointing north.
  const cx = (x0 + x1) / 2 - dy * bend;
  const cy = (y0 + y1) / 2 + dx * bend;
  const points: [number, number][] = [];
  for (let i = 0; i <= steps; i++) {
    const t = i / steps;
    const u = 1 - t;
    points.push(
      unproject([
        u * u * x0 + 2 * u * t * cx + t * t * x1,
        u * u * y0 + 2 * u * t * cy + t * t * y1,
      ]),
    );
  }
  return points;
}

/** Midpoint of an arc, where a label or a tether lands. */
export function arcMidpoint(from: LonLat, to: LonLat, bend = 0.16): [number, number] {
  const points = arcCoordinates(from, to, bend, 2);
  return points[1] ?? [from[0], from[1]];
}
