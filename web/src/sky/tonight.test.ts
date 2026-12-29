import { describe, expect, it } from "vitest";
import { auroraLine, kpLabel, stargazingLine, tonightLines } from "./tonight";

// SITE_TZ is America/Los_Angeles: 06:00Z is 10 PM, 07:00Z is 11 PM and 11:00Z is 3 AM.
const aurora = {
  kp_max: 6.33,
  from: "2027-01-08T06:00:00Z",
  to: "2027-01-08T09:00:00Z",
  high: false,
};
const stars = {
  start: "2027-01-08T07:00:00Z",
  end: "2027-01-08T11:00:00Z",
  moon_note: { kind: "sets" as const, at: "2027-01-08T08:40:00Z" },
};

describe("US-0125 tonight's sky lines", () => {
  it("writes Kp in SWPC's thirds", () => {
    expect([5.67, 6, 6.33, 7.67, 0, 9].map(kpLabel)).toEqual(["6−", "6", "6+", "8−", "0", "9"]);
  });

  it("says aurora is possible, from when, and to look north", () => {
    expect(auroraLine(aurora)).toBe(
      "Aurora possible tonight: Kp 6+ forecast from 10:00 PM. Look north.",
    );
    expect(auroraLine({ ...aurora, kp_max: 8, high: true })).toBe(
      "Aurora possible tonight: Kp 8 forecast from 10:00 PM. Look north. It may be high in the sky.",
    );
  });

  it("names the window and the moon that bounds it", () => {
    expect(stargazingLine(stars)).toBe("Clear and dark 11:00 PM–3:00 AM; moon sets 12:40 AM.");
    const rises = { kind: "rises" as const, at: "2027-01-08T11:30:00Z" };
    expect(stargazingLine({ ...stars, moon_note: rises })).toBe(
      "Clear and dark 11:00 PM–3:00 AM; moon rises 3:30 AM.",
    );
    const down = { kind: "down" as const, at: null };
    expect(stargazingLine({ ...stars, moon_note: down })).toMatch(/; no moon\.$/);
    const thin = { kind: "thin" as const, at: null };
    expect(stargazingLine({ ...stars, moon_note: thin })).toMatch(/; thin moon\.$/);
  });

  it("gives aurora first, and nothing on a quiet night or an older file", () => {
    expect(tonightLines({ aurora, stargazing: stars }).map((l) => l.key)).toEqual([
      "aurora",
      "stars",
    ]);
    expect(tonightLines({ aurora: null, stargazing: stars }).map((l) => l.key)).toEqual(["stars"]);
    expect(tonightLines({ aurora: null, stargazing: null })).toEqual([]);
    expect(tonightLines(undefined)).toEqual([]);
  });
});
