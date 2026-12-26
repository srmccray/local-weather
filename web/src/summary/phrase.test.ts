import { describe, expect, it } from "vitest";
import type { SummaryClause } from "../api/readModels";
import { clockWhen, phrase, when } from "./phrase";

// 10:00 AM Pacific on Christmas Day.
const NOW = new Date("2026-12-25T18:00:00Z");
const c = (kind: SummaryClause["kind"], over: Partial<SummaryClause> = {}): SummaryClause => ({
  kind,
  at: null,
  value: null,
  until: null,
  ...over,
});

describe("summary phrasing (TASK-0064)", () => {
  it.each([
    ["2026-12-25T18:10:00Z", "now"],
    ["2026-12-25T18:29:59Z", "now"],
    ["2026-12-25T21:00:00Z", "about 1 PM"],
    ["2026-12-26T07:00:00Z", "about 11 PM"],
    ["2026-12-26T07:20:00Z", "about 11 PM"],
    ["2026-12-26T07:40:00Z", "about 12 AM tomorrow"],
    ["2026-12-26T14:00:00Z", "tomorrow morning"],
    ["2026-12-26T19:29:00Z", "tomorrow morning"],
    ["2026-12-26T20:00:00Z", "about 12 PM tomorrow"],
    ["2026-12-27T20:00:00Z", "about 12 PM on Sunday"],
  ])("%s is %s", (iso, text) => {
    expect(when(iso, NOW)).toBe(text);
  });

  it("tide times are exact", () => {
    expect(clockWhen("2026-12-26T03:48:00Z", NOW)).toBe("7:48 PM");
    expect(clockWhen("2026-12-26T15:05:00Z", NOW)).toBe("7:05 AM tomorrow");
  });

  it("reads rain from about 11 PM, then gusts to 30 mph tomorrow morning", () => {
    const clauses = [
      c("rain_start", { at: "2026-12-26T07:00:00Z" }),
      c("rain_peak", { at: "2026-12-26T10:00:00Z", value: 3 }),
      c("gust", { at: "2026-12-26T16:00:00Z", value: 13.4 }),
    ];
    expect(phrase(clauses, "US", NOW)).toBe(
      "Rain from about 11 PM, heaviest about 2 AM tomorrow. Gusts to 30 mph tomorrow morning.",
    );
    expect(phrase(clauses.slice(2), "Metric", NOW)).toBe("Gusts to 13 m/s tomorrow morning.");
  });

  it("words warnings, floods, freezes, swings, king tides and quiet days", () => {
    expect(
      phrase([c("warning", { value: "Gale Warning", until: "2026-12-26T02:00:00Z" })], "US", NOW),
    ).toBe("Gale Warning until 6:00 PM.");
    expect(
      phrase(
        [c("coastal_flood", { value: "Coastal Flood Advisory", until: "2026-12-26T20:00:00Z" })],
        "US",
        NOW,
      ),
    ).toBe("Coastal Flood Advisory until 12:00 PM tomorrow.");
    expect(phrase([c("warning", { value: "Storm Warning" })], "US", NOW)).toBe(
      "Storm Warning in effect.",
    );
    expect(phrase([c("freeze", { at: "2026-12-26T14:00:00Z", value: -0.5 })], "US", NOW)).toBe(
      "Freezing, 31°F tomorrow morning.",
    );
    expect(phrase([c("swing", { value: 8.3 })], "US", NOW)).toBe("A 15°F swing in temperature.");
    expect(phrase([c("swing", { value: 8.3 })], "Metric", NOW)).toBe("A 8°C swing in temperature.");
    expect(
      phrase([c("dry"), c("king_tide", { at: "2026-12-26T03:48:00Z", value: 3.4 })], "US", NOW),
    ).toBe("Dry and calm through tomorrow. King tide at 7:48 PM.");
  });

  it("words rain that is already falling", () => {
    expect(phrase([c("rain_end")], "US", NOW)).toBe("Rain through tomorrow.");
    expect(phrase([c("rain_end", { at: "2026-12-25T22:00:00Z" })], "US", NOW)).toBe(
      "Rain easing by about 2 PM.",
    );
    expect(phrase([c("rain_start", { at: "2026-12-25T18:00:00Z" })], "US", NOW)).toBe(
      "Rain starting now.",
    );
  });

  it("skips what it cannot word", () => {
    expect(phrase([c("rain_peak", { at: "2026-12-26T10:00:00Z" })], "US", NOW)).toBe(
      "Heaviest about 2 AM tomorrow.",
    );
    expect(phrase([c("king_tide"), c("swing")], "US", NOW)).toBe("");
  });
});
