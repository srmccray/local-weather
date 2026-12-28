import { describe, expect, it } from "vitest";
import type { SummaryClause } from "../api/readModels";
import { frostText, phrase } from "./phrase";

// 6:00 PM Pacific on Christmas Day.
const NOW = new Date("2026-12-26T02:00:00Z");
const frost = (
  value: string,
  detail: Partial<NonNullable<SummaryClause["detail"]>> = {},
  at: string | null = "2026-12-26T10:00:00Z",
): SummaryClause => ({
  kind: "frost",
  at,
  value,
  until: null,
  detail: { level: "light", low_c: -0.6, clear_calm: true, white: true, ...detail },
});

describe("US-0081 frost tonight", () => {
  it.each([
    ["US", frost("light"), "Frost likely after 2 AM (low 31°F, clear and calm)"],
    ["Metric", frost("light"), "Frost likely after 2 AM (low -1°C, clear and calm)"],
    ["US", frost("hard", { low_c: -3.3, clear_calm: false }), "Hard freeze after 2 AM (low 26°F)"],
    [
      "US",
      frost("killing", { low_c: -6.1, clear_calm: false }),
      "Killing freeze after 2 AM (low 21°F)",
    ],
    [
      "US",
      frost("light", { white: false }),
      "Frost likely after 2 AM (low 31°F, clear and calm, dry air, so little visible frost)",
    ],
    ["US", frost("light", { low_c: null, clear_calm: false }), "Frost likely after 2 AM"],
    [
      "US",
      frost("light", {}, "2026-12-26T02:20:00Z"),
      "Frost likely now (low 31°F, clear and calm)",
    ],
    ["US", frost("light", {}, null), "Frost likely now (low 31°F, clear and calm)"],
  ] as const)("%s: %j", (units, c, text) => {
    expect(frostText(c, units, NOW)).toBe(text);
  });

  it("drops an unknown level and joins the sentence", () => {
    expect(frostText(frost("none"), "US", NOW)).toBeNull();
    const rain: SummaryClause = {
      kind: "rain_start",
      at: "2026-12-26T05:00:00Z",
      value: null,
      until: null,
    };
    expect(phrase([rain, frost("light")], "US", NOW)).toBe(
      "Rain from about 9 PM. Frost likely after 2 AM (low 31°F, clear and calm).",
    );
  });
});
