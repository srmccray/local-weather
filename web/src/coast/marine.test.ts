import { describe, expect, it } from "vitest";
import { hourAt, wavesText, windText } from "./marine";

const wind = (
  direction: string | null,
  min_kt: number,
  max_kt: number,
  gust_kt: number | null,
) => ({
  direction,
  min_kt,
  max_kt,
  gust_kt,
  min_ms: 0,
  max_ms: 0,
  gust_ms: null,
});

describe("marine formatting (TASK-0024)", () => {
  it.each([
    [wind("SE", 10, 15, null), "SE 10–15 kt"],
    [wind("S", 25, 35, 45), "S 25–35 kt, gusts 45"],
    [wind("W", 0, 5, null), "W 5 kt or less"],
    [wind("variable", 5, 5, null), "Variable 5 kt"],
    [wind(null, 0, 5, null), "Light"],
    [null, "—"],
  ])("wind %j reads %s", (w, text) => expect(windText(w)).toBe(text));

  it.each([
    [{ min_ft: 0, max_ft: 2, min_m: 0, max_m: 0.61 }, "2 ft or less"],
    [{ min_ft: 3, max_ft: 4, min_m: 0.91, max_m: 1.22 }, "3–4 ft"],
    [{ min_ft: 3, max_ft: 3, min_m: 0.91, max_m: 0.91 }, "3 ft"],
    [null, "—"],
  ])("waves %j read %s", (v, text) => expect(wavesText(v)).toBe(text));

  it("picks the hour at or before now", () => {
    const hours = ["2026-12-25T20:00:00Z", "2026-12-25T21:00:00Z", "2026-12-25T22:00:00Z"].map(
      (time) => ({ time }),
    );
    expect(hourAt(hours, Date.parse("2026-12-25T21:30:00Z"))?.time).toBe(hours[1].time);
    expect(hourAt(hours, Date.parse("2026-12-25T22:00:00Z"))?.time).toBe(hours[2].time);
    expect(hourAt(hours, Date.parse("2026-12-25T19:00:00Z"))?.time).toBe(hours[0].time);
    expect(hourAt([], 0)).toBeNull();
  });
});
