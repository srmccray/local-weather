import { describe, expect, it } from "vitest";
import type { SkyDay } from "../api/readModels";
import { loadTheme, resolveTheme, skyTheme } from "./theme";

function day(date: string, dawn: string, dusk: string): SkyDay {
  return {
    date,
    sun: {
      civil_dawn: dawn,
      sunrise: null,
      solar_noon: dawn,
      sunset: null,
      civil_dusk: dusk,
      golden_morning: null,
      golden_evening: null,
      day_length_s: null,
      day_length_change_s: null,
    },
    moon: { name: "Full Moon", illumination: 1, age_days: 15 },
  };
}

// Civil dawn 07:21 PST and dusk 16:57 PST on 2026-12-25 and 26.
const DAYS = [
  day("2026-12-25", "2026-12-25T15:21:00Z", "2026-12-26T00:57:00Z"),
  day("2026-12-26", "2026-12-26T15:21:00Z", "2026-12-27T00:57:00Z"),
];
const at = (iso: string) => new Date(iso);

describe("theme from the almanac (TASK-0022)", () => {
  it.each([
    ["2026-12-25T15:20:59Z", "night"], // a second before dawn
    ["2026-12-25T15:21:00Z", "day"],
    ["2026-12-26T00:56:59Z", "day"],
    ["2026-12-26T01:07:00Z", "night"], // 10 minutes after civil dusk
    ["2026-12-26T09:00:00Z", "night"],
    ["2026-12-26T16:00:00Z", "day"],
    ["2026-12-28T02:00:00Z", null], // past the almanac's range by more than a day
    ["2026-12-24T14:00:00Z", null],
  ] as const)("%s is %s", (iso, theme) => expect(skyTheme(at(iso), DAYS)).toBe(theme));

  it("lets an explicit choice win and System follow the sky", () => {
    const night = at("2026-12-26T01:07:00Z");
    expect(resolveTheme("Day", night, DAYS)).toBe("day");
    expect(resolveTheme("Night", at("2026-12-25T20:00:00Z"), DAYS)).toBe("night");
    expect(resolveTheme("System", night, DAYS)).toBe("night");
    expect(resolveTheme("System", night, null)).toBeNull();
    expect(skyTheme(night, [])).toBeNull();
  });

  it("defaults to System", () => {
    expect(loadTheme({ getItem: () => null } as unknown as Storage)).toBe("System");
    expect(loadTheme({ getItem: () => "Night" } as unknown as Storage)).toBe("Night");
    expect(loadTheme({ getItem: () => "bogus" } as unknown as Storage)).toBe("System");
  });
});
