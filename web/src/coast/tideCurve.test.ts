import { describe, expect, it } from "vitest";
import type { Alert } from "../api/readModels";
import {
  bracket,
  coastalFlood,
  direction,
  heightAt,
  kingAhead,
  samples,
  toExtremes,
  whenWord,
  type Extreme,
} from "./tideCurve";

function rng(seed: number) {
  let s = seed >>> 0;
  return () => {
    s = (s * 1664525 + 1013904223) >>> 0;
    return s / 2 ** 32;
  };
}

const HOUR = 3_600_000;
const low: Extreme = { t: 0, h: -1, kind: "low", king: false };
const high: Extreme = { t: 6 * HOUR, h: 3, kind: "high", king: true };
const next: Extreme = { t: 12 * HOUR, h: 0, kind: "low", king: false };
const XS = [low, high, next];

describe("tide curve (TASK-0021)", () => {
  it("equals the extremes at their times and the mean halfway", () => {
    expect(heightAt(0, XS)).toBe(-1);
    expect(heightAt(6 * HOUR, XS)).toBeCloseTo(3);
    expect(heightAt(3 * HOUR, XS)).toBeCloseTo(1);
    expect(heightAt(9 * HOUR, XS)).toBeCloseTo(1.5);
    expect(heightAt(-1, XS)).toBeNull();
    expect(heightAt(12 * HOUR + 1, XS)).toBeNull();
    expect(
      heightAt(5, [
        { ...low, t: 5 },
        { ...high, t: 5 },
      ]),
    ).toBe(-1);
  });

  it("stays between the bracketing extremes and moves monotonically", () => {
    const r = rng(21);
    for (let k = 0; k < 100; k++) {
      const a: Extreme = { t: 0, h: r() * 4 - 2, kind: "low", king: false };
      const b: Extreme = { t: (1 + r() * 10) * HOUR, h: r() * 4 - 2, kind: "high", king: false };
      let previous = a.h;
      for (let i = 0; i <= 50; i++) {
        const h = heightAt(Math.min(b.t, (b.t * i) / 50), [a, b])!;
        expect(h).toBeGreaterThanOrEqual(Math.min(a.h, b.h) - 1e-9);
        expect(h).toBeLessThanOrEqual(Math.max(a.h, b.h) + 1e-9);
        if (b.h >= a.h) expect(h).toBeGreaterThanOrEqual(previous - 1e-9);
        else expect(h).toBeLessThanOrEqual(previous + 1e-9);
        previous = h;
      }
    }
  });

  it.each([
    [-1, "falling"],
    [0, "rising"],
    [3 * HOUR, "rising"],
    [6 * HOUR, "falling"],
    [11 * HOUR, "falling"],
    [12 * HOUR, null],
  ] as const)("direction at %s is %s", (t, d) => expect(direction(t, XS)).toBe(d));

  it("brackets, samples and sorts", () => {
    expect(bracket(7 * HOUR, XS)).toEqual([high, next]);
    expect(bracket(13 * HOUR, XS)).toBeNull();
    const s = samples(XS, -HOUR, 2 * HOUR, HOUR);
    expect(s.map((p) => p.t)).toEqual([-HOUR, 0, HOUR, 2 * HOUR]);
    expect(s[0].h).toBeNull();
    expect(
      toExtremes([
        { time: "2026-12-26T15:25:00Z", height_m: 4.154, kind: "high", king: true },
        { time: "2026-12-26T08:00:00Z", height_m: 1.1, kind: "low", king: false },
      ]).map((e) => e.kind),
    ).toEqual(["low", "high"]);
  });

  it("finds an active Coastal Flood alert", () => {
    const alert = (event: string) => ({ id: event, event }) as Alert;
    expect(coastalFlood([alert("Gale Warning"), alert("Coastal Flood Advisory")])?.event).toBe(
      "Coastal Flood Advisory",
    );
    expect(coastalFlood([alert("Coastal Flood Warning")])?.event).toBe("Coastal Flood Warning");
    expect(coastalFlood([alert("Flood Watch")])).toBeNull();
    expect(coastalFlood([])).toBeNull();
  });
});

describe("US-0097 the king tide in words", () => {
  // 2026-12-28 10:00 PST is 18:00 UTC.
  const at = (iso: string) => Date.parse(iso);
  const morning = at("2026-12-28T18:00:00Z");
  const ext = (iso: string, king: boolean, kind: "high" | "low" = "high") => ({
    t: at(iso),
    h: 3.1,
    kind,
    king,
  });

  it("finds the next king high within 24 hours only", () => {
    const xs = [
      ext("2026-12-28T16:00:00Z", true), // before now
      ext("2026-12-29T03:00:00Z", false),
      ext("2026-12-29T08:51:00Z", true), // 00:51 PST tonight
    ];
    expect(kingAhead(xs, morning)?.t).toBe(at("2026-12-29T08:51:00Z"));
    expect(kingAhead([ext("2026-12-29T19:00:00Z", true)], morning)).toBeNull(); // 25 h
    expect(kingAhead([ext("2026-12-28T20:00:00Z", true, "low")], morning)).toBeNull();
    expect(kingAhead([], morning)).toBeNull();
  });

  it("says tonight from 18:00 to 06:00, else today or tomorrow", () => {
    expect(whenWord(at("2026-12-29T08:51:00Z"), morning)).toBe("tonight"); // 00:51
    expect(whenWord(at("2026-12-29T02:00:00Z"), morning)).toBe("tonight"); // 18:00
    expect(whenWord(at("2026-12-29T13:59:00Z"), morning)).toBe("tonight"); // 05:59
    expect(whenWord(at("2026-12-28T21:00:00Z"), morning)).toBe("today"); // 13:00
    expect(whenWord(at("2026-12-29T14:00:00Z"), morning)).toBe("tomorrow"); // 06:00
  });
});
