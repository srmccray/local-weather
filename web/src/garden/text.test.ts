import { describe, expect, it } from "vitest";
import { gardenFixture } from "./fixture";
import { chillText, dayLabel, degreeDays, gddText } from "./text";

const g = gardenFixture().gdd;

describe("US-0083 garden wording", () => {
  it.each([
    ["US", g, "1,234 GDD since Jan 1, 120 ahead of normal."],
    ["Metric", g, "686 GDD (°C) since Jan 1, 67 ahead of normal."],
    ["US", { ...g, normal_f: 1300 }, "1,234 GDD since Jan 1, 66 behind normal."],
    ["US", { ...g, normal_f: 1234.0 }, "1,234 GDD since Jan 1, level with normal."],
    ["US", { ...g, normal_f: null }, "1,234 GDD since Jan 1. No normal for these days."],
    ["US", { ...g, total_f: 0, normal_f: 0 }, "0 GDD since Jan 1, level with normal."],
  ] as const)("%s %j", (units, gdd, text) => {
    expect(gddText(gdd, units)).toBe(text);
  });

  it("words chill hours, units and days", () => {
    const c = gardenFixture().chill;
    expect(chillText(c)).toBe("412 chill hours since Nov 1 (18 estimated from station readings).");
    expect(chillText({ ...c, hours: 1, estimated: 0 })).toBe("1 chill hour since Nov 1.");
    expect(chillText({ ...c, hours: 1500, estimated: 0 })).toBe("1,500 chill hours since Nov 1.");
    expect(degreeDays(90, "Metric")).toBe("50 GDD (°C)");
    expect(dayLabel("2026-12-25")).toBe("Fri");
  });
});
