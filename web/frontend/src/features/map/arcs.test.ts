import { describe, expect, it } from "vitest";

import { arcCoordinates, arcMidpoint } from "./arcs";

const TASHKENT = [69.2401, 41.2995] as const;
const SAMARKAND = [66.9597, 39.6542] as const;
const FERGANA = [71.7864, 40.3842] as const;

describe("arcCoordinates", () => {
  it("starts and ends exactly on the two places", () => {
    const points = arcCoordinates(TASHKENT, SAMARKAND);
    expect(points).toHaveLength(49);
    expect(points[0]?.[0]).toBeCloseTo(TASHKENT[0], 9);
    expect(points[0]?.[1]).toBeCloseTo(TASHKENT[1], 9);
    expect(points.at(-1)?.[0]).toBeCloseTo(SAMARKAND[0], 9);
    expect(points.at(-1)?.[1]).toBeCloseTo(SAMARKAND[1], 9);
  });

  it("bends to the left of the direction of travel", () => {
    // Travelling east, the left-hand side is north: the middle of the arc lies north of the straight line.
    const west = [60, 40] as const;
    const east = [70, 40] as const;
    const mid = arcMidpoint(west, east);
    expect(mid[1]).toBeGreaterThan(40);
    // Travelling west it bends south, so the two directions of a corridor part.
    const back = arcMidpoint(east, west);
    expect(back[1]).toBeLessThan(40);
    // Web Mercator stretches latitude a little, so the two bends match to a few hundredths of a degree.
    expect(mid[1] - 40).toBeCloseTo(40 - back[1], 1);
  });

  it("keeps A to B and B to A apart in the middle", () => {
    const there = arcMidpoint(TASHKENT, FERGANA);
    const back = arcMidpoint(FERGANA, TASHKENT);
    expect(Math.hypot(there[0] - back[0], there[1] - back[1])).toBeGreaterThan(0.2);
  });

  it("is a straight line when there is no bend", () => {
    const points = arcCoordinates([60, 40], [70, 40], 0, 4);
    for (const point of points) expect(point[1]).toBeCloseTo(40, 9);
  });

  it("makes a longer route bend further, in proportion", () => {
    const short = arcMidpoint([60, 40], [62, 40]);
    const long = arcMidpoint([60, 40], [70, 40]);
    expect(long[1] - 40).toBeGreaterThan((short[1] - 40) * 4);
  });
});
