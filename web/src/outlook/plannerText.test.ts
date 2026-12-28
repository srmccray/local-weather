import { describe, expect, it } from "vitest";
import type { PlannerActivity } from "../api/readModels";
import { horizonText, noneText, reasonText, windowText } from "./plannerText";

// 10:00 PST on Saturday Dec 26, 2026.
const NOW = new Date("2026-12-26T18:00:00Z");
const pst = (day: number, hour: number) =>
  new Date(Date.UTC(2026, 11, day, hour + 8)).toISOString();

describe("US-0085 window wording", () => {
  it.each([
    [pst(26, 14), pst(26, 17), "today 2–5 PM"],
    [pst(27, 11), pst(27, 16), "tomorrow 11 AM–4 PM"],
    [pst(27, 8), pst(27, 11), "tomorrow 8–11 AM"],
    [pst(29, 9), pst(29, 13), "Tue 9 AM–1 PM"],
    [pst(26, 22), pst(27, 1), "today 10 PM–tomorrow 1 AM"],
    [pst(28, 23), pst(29, 2), "Mon 11 PM–Tue 2 AM"],
    [pst(26, 20), pst(27, 0), "today 8 PM–12 AM"],
  ])("%s to %s", (start, end, text) => {
    expect(windowText({ start, end }, NOW)).toBe(text);
  });

  it("follows the site's zone, not the browser's, across DST", () => {
    // 2027-03-14 is the spring-forward day: 09:00 PDT is 16:00 UTC.
    const start = "2027-03-14T16:00:00Z";
    expect(
      windowText({ start, end: "2027-03-14T19:00:00Z" }, new Date("2027-03-14T15:00:00Z")),
    ).toBe("today 9 AM–12 PM");
    expect(
      windowText({ start, end: "2027-03-14T18:00:00Z" }, new Date("2027-03-13T18:00:00Z")),
    ).toBe("tomorrow 9–11 AM");
  });

  it("says plainly when nothing fits", () => {
    const kayak: PlannerActivity = {
      name: "kayak",
      label: "Kayaking",
      min_hours: 2,
      windows: [],
      none_because: "small craft advisory",
    };
    const week = pst(33, 0);
    expect(noneText(kayak, week, NOW)).toBe(
      "No kayaking window fits this week: a small craft advisory is up.",
    );
    expect(noneText({ ...kayak, none_because: null }, pst(28, 0), NOW)).toBe(
      "No kayaking window fits in the forecast: no hours are forecast.",
    );
    expect(horizonText(null, NOW)).toBe("in the forecast");
    expect(horizonText(new Date(NOW.getTime() + 5 * 86_400_000).toISOString(), NOW)).toBe(
      "this week",
    );
    expect(horizonText(new Date(NOW.getTime() + 5 * 86_400_000 - 1).toISOString(), NOW)).toBe(
      "in the forecast",
    );
    expect(reasonText("humidity")).toBe("it is too humid");
    expect(reasonText("something new")).toBe("something new");
  });
});
