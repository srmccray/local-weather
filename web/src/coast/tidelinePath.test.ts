import { describe, expect, it } from "vitest";
import { TIDELINE_HEIGHT, TIDELINE_WIDTH, tidelinePath } from "./tidelinePath";

const nums = (d: string) => [...d.matchAll(/[ML]([\d.]+) ([\d.]+)/g)].map((m) => [+m[1], +m[2]]);

describe("tideline path (TASK-0062)", () => {
  it("spans the box with high water at the top", () => {
    const d = tidelinePath([
      { t: 0, h: 0 },
      { t: 50, h: 2 },
      { t: 100, h: 1 },
    ])!;
    const pts = nums(d);
    expect(pts[0][0]).toBe(0);
    expect(pts[2][0]).toBe(TIDELINE_WIDTH);
    expect(pts[1][1]).toBe(1.5);
    expect(pts[0][1]).toBe(TIDELINE_HEIGHT - 1.5);
    expect(pts[2][1]).toBeCloseTo(TIDELINE_HEIGHT / 2, 5);
  });

  it("breaks the line across gaps and needs two known points", () => {
    expect(tidelinePath([])).toBeNull();
    expect(tidelinePath([{ t: 0, h: 1 }])).toBeNull();
    expect(
      tidelinePath([
        { t: 0, h: 1 },
        { t: 1, h: null },
      ]),
    ).toBeNull();
    const d = tidelinePath([
      { t: 0, h: 1 },
      { t: 1, h: 2 },
      { t: 2, h: null },
      { t: 3, h: 1 },
      { t: 4, h: 2 },
    ])!;
    expect(d.match(/M/g)).toHaveLength(2);
  });

  it("a flat tide sits mid-box", () => {
    const d = tidelinePath([
      { t: 0, h: 1 },
      { t: 1, h: 1 },
    ])!;
    expect(nums(d).map((p) => p[1])).toEqual([TIDELINE_HEIGHT / 2, TIDELINE_HEIGHT / 2]);
  });
});
