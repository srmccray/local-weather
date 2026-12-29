import { describe, expect, it } from "vitest";
import { DROP_COUNT, DROPS, falling, STAR_COUNT, starOpacity, STARS } from "./skyDetail";

describe("US-0105 stars and falling weather", () => {
  it("shows stars only at night under less than half cloud", () => {
    expect(starOpacity("night", 0)).toBe(1);
    expect(starOpacity("night", 25)).toBe(0.55);
    expect(starOpacity("night", 50)).toBe(0);
    expect(starOpacity("night", null)).toBe(1);
    for (const phase of ["day", "dawn", "dusk"] as const) expect(starOpacity(phase, 0)).toBe(0);
  });

  it("dims monotonically as cloud thickens", () => {
    const os = Array.from({ length: 51 }, (_, c) => starOpacity("night", c));
    expect([...os].sort((a, b) => b - a)).toEqual(os);
    for (const o of os) expect(o >= 0 && o <= 1).toBe(true);
  });

  it("lets rain or snow fall while it falls, and nothing otherwise", () => {
    expect(falling({ cover: 100, precip: "rain", fog: false })).toBe("rain");
    expect(falling({ cover: 90, precip: "snow", fog: false })).toBe("snow");
    expect(falling({ cover: 100, precip: null, fog: true })).toBeNull();
  });

  it("places the same stars and drops on every load, inside their boxes", () => {
    expect(STARS).toHaveLength(STAR_COUNT);
    expect(DROPS).toHaveLength(DROP_COUNT);
    for (const s of STARS) expect(s.x >= 0 && s.x <= 160 && s.y >= 0 && s.y <= 50).toBe(true);
    for (const d of DROPS)
      expect(d.left >= 0 && d.left <= 100 && d.delay >= 0 && d.delay <= 1).toBe(true);
    expect(new Set(STARS.map((s) => `${s.x},${s.y}`)).size).toBe(STAR_COUNT);
  });
});
