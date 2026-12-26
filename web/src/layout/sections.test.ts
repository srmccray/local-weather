import { describe, expect, it } from "vitest";
import { SECTIONS, SPY_SLACK_PX, currentSection } from "./sections";

describe("scroll spy (TASK-0065)", () => {
  const line = 104;
  it.each([
    [[200, 900, 1500, 2100], false, 0],
    [[-400, line + SPY_SLACK_PX, 700, 1300], false, 1],
    [[-400, line + SPY_SLACK_PX + 1, 700, 1300], false, 0],
    [[-1400, -600, -10, 500], false, 2],
    [[-1400, -600, -10, 500], true, 3],
    [[], true, 0],
    [[], false, 0],
  ])("tops %j (bottom %s) → %i", (tops, atBottom, current) => {
    expect(currentSection(tops as number[], line, atBottom as boolean)).toBe(current);
  });

  it("names four sections, each with a heading to focus", () => {
    expect(SECTIONS.map((s) => s.label)).toEqual(["Now", "Coast", "Sky", "Climate"]);
    expect(new Set(SECTIONS.map((s) => s.heading)).size).toBe(4);
  });
});
