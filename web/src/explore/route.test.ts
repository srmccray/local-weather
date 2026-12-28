import { describe, expect, it } from "vitest";
import { DEFAULT_VIEW, formatView, isExplore, parseView, rangeOf, type View } from "./route";

describe("US-0076 explorer URL", () => {
  it("knows its own URLs", () => {
    expect(isExplore("#/explore")).toBe(true);
    expect(isExplore("#/explore?v=x")).toBe(true);
    expect(isExplore("#/explorer")).toBe(false);
    expect(isExplore("")).toBe(false);
    expect(isExplore("#now")).toBe(false);
    expect(parseView("#now")).toBeNull();
    expect(parseView("#/explore")).toEqual(DEFAULT_VIEW);
  });

  const views: View[] = [
    DEFAULT_VIEW,
    {
      variable: "wind_gust_ms",
      stations: ["KPAE", "KNUW"],
      range: "7d",
      brush: null,
      view: "series",
    },
    {
      variable: "daily.tmax_c",
      stations: ["era5"],
      range: { from: "1950-01-01", to: "1950-12-31" },
      brush: [0.25, 0.75],
      view: "calendar",
    },
    {
      variable: "temperature_c",
      stations: ["C1035", "K0S9", "KPAE", "KNUW"],
      range: "all",
      brush: [0, 1],
      view: "coverage",
    },
    {
      variable: "precip_last_hour_mm",
      stations: [],
      range: "1y",
      brush: [0.1234, 0.9],
      view: "wind",
    },
  ];
  it.each(views)("round-trips %j", (view) => {
    expect(parseView(formatView(view))).toEqual(view);
  });

  it("formats readably", () => {
    expect(formatView(views[1])).toBe("#/explore?v=wind_gust_ms&s=KPAE,KNUW&r=7d");
    expect(formatView(views[2])).toBe(
      "#/explore?v=daily.tmax_c&s=era5&from=1950-01-01&to=1950-12-31&b=0.25-0.75&view=calendar",
    );
  });

  it.each([
    ["#/explore?v=DROP%20TABLE", { variable: "temperature_c" }],
    ["#/explore?s=KPAE,KPAE,../x,A,B,C,D", { stations: ["KPAE", "A", "B", "C"] }],
    ["#/explore?r=2w", { range: "7d" }],
    ["#/explore?from=2026-02-30&to=2026-03-01", { range: "7d" }],
    ["#/explore?from=2026-03-02&to=2026-03-01&r=30d", { range: "30d" }],
    [
      "#/explore?from=2026-03-01&to=2026-03-01",
      { range: { from: "2026-03-01", to: "2026-03-01" } },
    ],
    ["#/explore?b=0.8-0.2", { brush: null }],
    ["#/explore?b=0-1.5", { brush: null }],
    ["#/explore?b=.2-.4", { brush: [0.2, 0.4] }],
    ["#/explore?view=map", { view: "series" }],
  ])("falls back on bad parts: %s", (hash, part) => {
    expect(parseView(hash)).toMatchObject(part);
  });

  it("turns ranges into instants", () => {
    const now = new Date("2026-12-20T12:00:00Z");
    expect(rangeOf("24h", now, null)).toEqual({ from: new Date("2026-12-19T12:00:00Z"), to: now });
    expect(rangeOf("7d", now, null).from).toEqual(new Date("2026-12-13T12:00:00Z"));
    expect(rangeOf("30d", now, null).from).toEqual(new Date("2026-11-20T12:00:00Z"));
    expect(rangeOf("1y", now, null).from).toEqual(new Date("2025-12-20T12:00:00Z"));
    const earliest = new Date("1895-11-01T00:00:00Z");
    expect(rangeOf("all", now, earliest)).toEqual({ from: earliest, to: now });
    expect(rangeOf("all", now, null).from).toEqual(new Date("2025-12-20T12:00:00Z"));
    expect(rangeOf({ from: "2026-12-01", to: "2026-12-02" }, now, null)).toEqual({
      from: new Date("2026-12-01T00:00:00Z"),
      to: new Date("2026-12-02T23:59:59Z"),
    });
  });
});
