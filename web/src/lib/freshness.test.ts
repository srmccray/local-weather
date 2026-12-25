import { describe, expect, it } from "vitest";
import { ageMinutes, ageText, freshness } from "./freshness";

describe("freshness (TASK-0017)", () => {
  it.each([
    [0, "fresh"],
    [89, "fresh"],
    [90, "aging"],
    [179, "aging"],
    [180, "stale"],
  ] as const)("%s minutes is %s", (m, state) => expect(freshness(m)).toBe(state));

  it.each([
    [0, "just now"],
    [12, "12 min ago"],
    [60, "1 h ago"],
    [125, "2 h 5 min ago"],
    [400, "6 h ago"],
  ])("%s minutes reads %s", (m, text) => expect(ageText(m)).toBe(text));

  it("never reports a negative age", () => {
    const now = new Date("2026-12-25T12:00:00Z");
    expect(ageMinutes("2026-12-25T11:48:00Z", now)).toBe(12);
    expect(ageMinutes("2026-12-25T12:05:00Z", now)).toBe(0);
  });
});
