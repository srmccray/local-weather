import { describe, expect, it } from "vitest";
import { change, clockTime, duration } from "./time";

describe("time formatting (TASK-0022)", () => {
  it("shows clock times in the site's zone", () => {
    expect(clockTime("2026-12-21T15:58:09Z")).toBe("7:58 AM");
    expect(clockTime("2026-06-22T04:13:43Z")).toBe("9:13 PM");
    expect(clockTime(null)).toBe("—");
  });

  it.each([
    [30084, "8h 21m"],
    [57822, "16h 4m"],
    [null, "—"],
  ])("duration(%s) = %s", (s, out) => expect(duration(s)).toBe(out));

  it.each([
    [72, "+1m 12s"],
    [-34, "−34s"],
    [0, "±0s"],
    [-125, "−2m 5s"],
    [null, "—"],
  ])("change(%s) = %s", (s, out) => expect(change(s)).toBe(out));
});
