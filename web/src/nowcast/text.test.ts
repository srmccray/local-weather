import { describe, expect, it } from "vitest";
import { nowcastFixture } from "./fixture";
import { announceKey, barScale, isStale, minutesUntil, nowcastText } from "./text";

// 15:00 PST, Dec 28 2026.
const NOW = new Date("2026-12-28T23:00:00Z");
const at = (min: number) => new Date(NOW.getTime() + min * 60_000).toISOString();
const rain = nowcastFixture(NOW.getTime(), { start: at(15), end: at(40), horizon: at(120) });

describe("US-0089 nowcast wording", () => {
  it.each([
    ["starting soon", rain, "Light rain starting in about 15 min, easing by 3:40 PM"],
    [
      "now",
      { ...rain, start: at(2), intensity: "moderate" },
      "Moderate rain now, easing by 3:40 PM",
    ],
    [
      "past the horizon",
      { ...rain, start: at(-10), end: null },
      "Light rain now, continuing past 5:00 PM",
    ],
    ["no horizon", { ...rain, end: null, horizon: null }, "Light rain starting in about 15 min"],
    [
      "snow",
      { ...rain, precip: "snow", intensity: "heavy" },
      "Heavy snow starting in about 15 min, easing by 3:40 PM",
    ],
    [
      "low confidence",
      { ...rain, confidence: "low" },
      "Light rain starting in about 15 min, easing by 3:40 PM (low confidence)",
    ],
    ["showers", { ...rain, kind: "showers", start: null }, "Showers possible in the next 2 hours"],
    [
      "unsure showers",
      { ...rain, kind: "showers", confidence: "low" },
      "Showers possible in the next 2 hours (low confidence)",
    ],
    ["dry", { ...rain, kind: "dry", start: null }, "No rain in the next 2 hours"],
    [
      "dry with a watch",
      { ...rain, kind: "dry", start: null, alert: "Flood Watch" },
      "No rain shown in the next 2 hours; a Flood Watch is in effect",
    ],
  ] as const)("%s", (_, cast, text) => {
    expect(nowcastText(cast, NOW)).toBe(text);
  });

  it("rounds minutes to 5, never below 5", () => {
    expect([3, 7, 8, 12.4, 13, 61].map((m) => minutesUntil(at(m), NOW))).toEqual([
      5, 5, 10, 10, 15, 60,
    ]);
  });

  it("is stale after 45 minutes, and announces only a change of kind or start", () => {
    expect(isStale(at(-45), NOW)).toBe(false);
    expect(isStale(at(-45.1), NOW)).toBe(true);
    expect(isStale(undefined, NOW)).toBe(true);
    expect(announceKey(rain)).toBe(announceKey({ ...rain, end: at(50) }));
    expect(announceKey(rain)).not.toBe(announceKey({ ...rain, start: at(20) }));
    expect(announceKey(rain)).not.toBe(announceKey({ ...rain, kind: "showers" }));
  });

  it("scales bars by the square root, capped at heavy", () => {
    expect([null, 0, 1.9, 7.6, 20].map(barScale)).toEqual([0, 0, 0.5, 1, 1]);
  });
});
