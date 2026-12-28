import { describe, expect, it } from "vitest";
import { alertClock, bannerArea, rankAlerts, severityOf, unseenIds, untilText } from "./alerts";
import { loadSeen, saveSeen, SEEN_KEY } from "./seenAlerts";

const alert = (event: string, extra: Record<string, unknown> = {}) => ({
  id: event,
  event,
  severity: "Moderate",
  onset: null as string | null,
  sent: null as string | null,
  ends: null as string | null,
  expires: null as string | null,
  ...extra,
});

describe("alert severity and order (TASK-0071)", () => {
  it.each([
    ["Gale Warning", "Moderate", "warning"],
    ["Winter Storm Watch", "Moderate", "watch"],
    ["Coastal Flood Advisory", "Minor", "advisory"],
    ["Special Weather Statement", "Moderate", "advisory"],
    ["Special Weather Statement", "Severe", "warning"],
    ["Hydrologic Outlook", " extreme ", "warning"],
    ["Air Quality Alert", "Unknown", "advisory"],
  ])("%s (%s) is a %s", (event, severity, expected) => {
    expect(severityOf({ event, severity })).toBe(expected);
  });

  it("stacks warnings, then watches, then advisories, each by onset", () => {
    const ranked = rankAlerts([
      alert("Coastal Flood Advisory", { onset: "2026-12-25T10:00:00Z" }),
      alert("Small Craft Advisory", { onset: "2026-12-25T08:00:00Z" }),
      alert("Winter Storm Watch"),
      alert("Gale Warning", { sent: "2026-12-25T12:00:00Z" }),
      alert("Wind Warning", { onset: "2026-12-25T11:00:00Z" }),
    ]);
    expect(ranked.map((a) => a.event)).toEqual([
      "Wind Warning",
      "Gale Warning",
      "Winter Storm Watch",
      "Small Craft Advisory",
      "Coastal Flood Advisory",
    ]);
  });

  it("keeps the given order among equals and does not mutate", () => {
    const list = [alert("A Advisory"), alert("B Advisory")];
    expect(rankAlerts(list).map((a) => a.id)).toEqual(["A Advisory", "B Advisory"]);
    expect(rankAlerts([])).toEqual([]);
  });
});

describe("until (TASK-0071)", () => {
  // 2026-12-25 10:00 PST.
  const now = new Date("2026-12-25T18:00:00Z");
  it.each([
    [{ ends: "2026-12-26T02:00:00Z" }, "until 6 PM"],
    [{ ends: "2026-12-26T02:30:00Z" }, "until 6:30 PM"],
    [{ expires: "2026-12-27T02:00:00Z" }, "until 6 PM tomorrow"],
    [{ ends: "2026-12-28T20:00:00Z", expires: "2026-12-26T00:00:00Z" }, "until Monday 12 PM"],
    [{ ends: "2026-12-25T17:00:00Z" }, null],
    [{ ends: "not a time" }, null],
    [{}, null],
  ])("%j → %s", (times, text) => {
    expect(untilText({ ends: null, expires: null, ...times }, now)).toBe(text);
  });

  it("drops :00 only on the hour", () => {
    expect(alertClock(new Date("2026-12-25T18:00:00Z"))).toBe("10 AM");
    expect(alertClock(new Date("2026-12-25T18:05:00Z"))).toBe("10:05 AM");
  });
});

describe("seen alerts (TASK-0071)", () => {
  it("remembers ids and reports only new ones", () => {
    localStorage.clear();
    expect(loadSeen().size).toBe(0);
    saveSeen(["a", "b"]);
    expect(unseenIds([{ id: "a" }, { id: "c" }], loadSeen())).toEqual(["c"]);
    localStorage.setItem(SEEN_KEY, "{not json");
    expect(loadSeen().size).toBe(0);
    localStorage.setItem(SEEN_KEY, JSON.stringify(["x", 3]));
    expect([...loadSeen()]).toEqual(["x"]);
    saveSeen(Array.from({ length: 80 }, (_, i) => String(i)));
    expect(loadSeen().size).toBe(50);
  });
});

describe("US-0098 the banner's area", () => {
  it("names the first area and counts the rest", () => {
    expect(bannerArea("Admiralty Inlet")).toBe("Admiralty Inlet");
    expect(bannerArea("Admiralty Inlet Area; Island County; Western Skagit County")).toBe(
      "Admiralty Inlet Area and 2 more",
    );
    expect(bannerArea(" ; Island County ;")).toBe("Island County");
    expect(bannerArea("")).toBe("");
  });
});
