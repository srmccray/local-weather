import { describe, expect, it } from "vitest";
import {
  anomalyBin,
  coverageText,
  monthLabels,
  move,
  rainBin,
  sourceText,
  weekday,
  weeks,
} from "./calendar";

function rng(seed: number) {
  let s = seed >>> 0;
  return () => {
    s = (s * 1664525 + 1013904223) >>> 0;
    return s / 2 ** 32;
  };
}

function range(start: string, n: number): string[] {
  const t = Date.parse(`${start}T12:00:00Z`);
  return Array.from({ length: n }, (_, i) =>
    new Date(t + i * 86_400_000).toISOString().slice(0, 10),
  );
}

describe("history calendar (TASK-0025)", () => {
  it.each([
    ["2026-12-21", 0],
    ["2026-12-24", 3],
    ["2026-12-27", 6],
    ["2027-03-14", 6],
  ])("%s is weekday %i (Monday first)", (date, day) => expect(weekday(date)).toBe(day));

  it("lays every date out once, in order, in weeks of 7 (seeded)", () => {
    const r = rng(25);
    for (let k = 0; k < 100; k++) {
      const start = range("2024-01-01", 1 + Math.floor(r() * 900)).pop()!;
      const dates = range(start, 1 + Math.floor(r() * 400));
      const cols = weeks(dates);
      expect(cols.every((w) => w.length === 7)).toBe(true);
      expect(cols.flat().filter((d) => d !== null)).toEqual(dates);
      expect(cols[0].indexOf(dates[0])).toBe(weekday(dates[0]));
      expect(cols.length).toBe(Math.ceil((weekday(dates[0]) + dates.length) / 7));
    }
    expect(weeks([])).toEqual([]);
  });

  it("labels months at least four weeks apart", () => {
    const labels = monthLabels(weeks(range("2025-12-24", 366)));
    expect(labels[0]).toEqual({ label: "Dec", week: 0 });
    expect(labels.map((l) => l.label)).toEqual([
      "Dec", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
    ]); // prettier-ignore
    for (let i = 1; i < labels.length; i++) {
      expect(labels[i].week - labels[i - 1].week).toBeGreaterThanOrEqual(4);
    }
  });

  it.each([
    [null, null],
    [0, 0],
    [0.99, 0],
    [1, 1],
    [-1, -1],
    [2.99, 1],
    [3, 2],
    [-4.99, -2],
    [5, 3],
    [-12, -3],
  ])("anomaly %s is bin %s", (a, b) => expect(anomalyBin(a)).toBe(b));

  it.each([
    [null, null],
    [0, 0],
    [0.1, 1],
    [2.49, 1],
    [2.5, 2],
    [9.9, 2],
    [10, 3],
    [25, 4],
  ])("rain %s mm is bin %s", (mm, b) => expect(rainBin(mm)).toBe(b));

  it("names sources", () => {
    expect(sourceText({ source: "nws-observed", station: "KNUW", kind: "observed" })).toBe(
      "observed at KNUW",
    );
    expect(sourceText({ source: "nws-observed", station: "KPAE", kind: "partial", hours: 7 })).toBe(
      "observed at KPAE, 7 of 24 hours",
    );
    expect(sourceText({ source: "era5", station: "x", kind: "modelled" })).toBe("ERA5 (modelled)");
    expect(sourceText({ source: "cocorahs-greenbank", station: "x", kind: "observed" })).toBe(
      "CoCoRaHS Greenbank",
    );
    expect(sourceText({ source: "acis-coupeville", station: "x", kind: "observed" })).toBe(
      "Coupeville (observed)",
    );
    expect(sourceText({ source: "other", station: "x", kind: "modelled" })).toBe(
      "other (modelled)",
    );
    expect(sourceText(null)).toBe("no record");
  });

  it.each([
    [10, "ArrowDown", 11],
    [10, "ArrowUp", 9],
    [10, "ArrowRight", 17],
    [10, "ArrowLeft", 3],
    [3, "ArrowLeft", 3],
    [362, "ArrowRight", 362],
    [365, "ArrowDown", 365],
    [0, "ArrowUp", 0],
    [100, "Home", 0],
    [100, "End", 365],
    [100, "a", 100],
  ])("from %i, %s goes to %i", (i, key, next) => expect(move(i, key, 366)).toBe(next));
});

describe("coverageText (TASK-0051)", () => {
  it("names ERA5's newest day and pending days, singular and plural", () => {
    expect(coverageText(undefined)).toBeNull();
    expect(coverageText({ missing: [], overdue: [], era5_through: null })).toBeNull();
    expect(coverageText({ missing: [], overdue: [], era5_through: "2026-12-18" })).toEqual({
      text: "ERA5 through Dec 18",
      warn: false,
    });
    expect(coverageText({ missing: ["2026-12-23"], overdue: [], era5_through: null })).toEqual({
      text: "1 recent day pending",
      warn: false,
    });
    expect(
      coverageText({ missing: ["2026-12-01"], overdue: ["2026-12-01"], era5_through: null }),
    ).toEqual({ text: "1 day missing", warn: true });
  });
});
