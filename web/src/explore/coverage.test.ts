import { describe, expect, it } from "vitest";
import type { CoverageDoc } from "./api";
import { grid, problems, status, worst } from "./coverage";
import { pickStep, timeTicks } from "./timeScale";
import { lines, nearest, times } from "./seriesData";
import { converter, format } from "./units";

const hour = (h: number) => new Date(Date.UTC(2026, 11, 19, h)).toISOString();
const cell = (h: number, counts: Record<string, number>, late = 0, missed = false) => ({
  t: hour(h),
  counts,
  late,
  missed,
});

const doc = (endH: number): CoverageDoc => ({
  start: hour(0),
  end: hour(endH),
  providers: [
    {
      provider: "nws-observations",
      cadence_h: 1,
      hours: [
        cell(4, { succeeded: 1 }),
        cell(5, { failed: 1 }),
        cell(6, { failed: 1 }),
        cell(7, { failed: 1 }),
      ],
    },
    {
      provider: "open-meteo",
      cadence_h: 3,
      hours: [cell(8, {}, 0, true), cell(11, { succeeded: 1 }, 1)],
    },
  ],
});

describe("US-0108 recovered runs", () => {
  it("shows a retried success, or a failure caught up in the same hour, as recovered", () => {
    expect(status(cell(1, { recovered: 1 }))).toBe("recovered");
    expect(status(cell(1, { failed: 1, succeeded: 1 }))).toBe("recovered");
    expect(status(cell(1, { failed: 1 }))).toBe("failed");
    expect(status(cell(1, { failed: 1, recovered: 1 }, 1))).toBe("late");
    expect(worst("recovered", "ok")).toBe("recovered");
    expect(worst("recovered", "late")).toBe("late");
  });

  it("lists recovered hours among the problems", () => {
    const d: CoverageDoc = {
      start: hour(0),
      end: hour(3),
      providers: [
        { provider: "nws-forecast", cadence_h: 1, hours: [cell(1, { failed: 1, succeeded: 1 })] },
      ],
    };
    expect(problems(d)).toEqual([{ provider: "nws-forecast", t: hour(1), status: "recovered" }]);
  });
});

describe("US-0077 coverage", () => {
  it("ranks a cell's status", () => {
    expect(status(undefined)).toBe("none");
    expect(status(cell(0, {}))).toBe("none");
    expect(status(cell(0, { succeeded: 2 }))).toBe("ok");
    expect(status(cell(0, { succeeded: 1 }, 1))).toBe("late");
    expect(status(cell(0, {}, 0, true))).toBe("missed");
    // A success in the same hour means the failure was recovered (TASK-0108).
    expect(status(cell(0, { failed: 1, succeeded: 1 }, 1, true))).toBe("missed");
    expect(status(cell(0, { failed: 2 }, 1, true))).toBe("failed");
    expect(worst("ok", "late")).toBe("late");
    expect(worst("failed", "missed")).toBe("failed");
    expect(worst("none", "none")).toBe("none");
  });

  it("lays out hours for a day, with the 3 failures as 3 cells", () => {
    const g = grid(doc(24));
    expect(g.columns.length).toBe(24);
    expect(g.stepMs).toBe(3_600_000);
    const nws = g.rows[0].cells;
    expect(nws.slice(4, 8)).toEqual(["ok", "failed", "failed", "failed"]);
    expect(nws.filter((s) => s === "failed").length).toBe(3);
    expect(g.rows[1].cells[8]).toBe("missed");
    expect(g.rows[1].cells[11]).toBe("late");
    expect(problems(doc(24)).map((p) => [p.provider, p.t, p.status])).toEqual([
      ["nws-observations", hour(5), "failed"],
      ["nws-observations", hour(6), "failed"],
      ["nws-observations", hour(7), "failed"],
      ["open-meteo", hour(8), "missed"],
      ["open-meteo", hour(11), "late"],
    ]);
  });

  it("folds long ranges into days, keeping the worst status", () => {
    const g = grid(doc(24 * 7));
    expect(g.stepMs).toBe(86_400_000);
    expect(g.columns.length).toBe(7);
    expect(g.rows.map((r) => r.cells[0])).toEqual(["failed", "missed"]);
    expect(g.rows[0].cells[1]).toBe("none");
  });
});

describe("US-0077 ticks, samples and units", () => {
  it.each([
    [24 * 3_600_000, 6, 6 * 3_600_000],
    [7 * 86_400_000, 6, 2 * 86_400_000],
    [365 * 86_400_000, 6, 91 * 86_400_000],
    [130 * 365 * 86_400_000, 6, 25 * 365 * 86_400_000],
  ])("a %d ms span with %d ticks steps by %d ms", (span, max, step) => {
    expect(pickStep(span, max).ms).toBe(step);
  });

  it("puts ticks on whole hours, days and years inside the range", () => {
    const from = new Date("2026-12-19T00:30:00Z");
    const to = new Date("2026-12-20T00:00:00Z");
    const t = timeTicks(from, to, 6);
    expect(t.every((x) => x.t >= from && x.t <= to)).toBe(true);
    expect(t.every((x) => x.t.getUTCMinutes() === 0 && x.t.getUTCHours() % 6 === 0)).toBe(true);
    const years = timeTicks(new Date("1895-11-01T00:00:00Z"), new Date("2026-12-27T00:00:00Z"), 6);
    expect(years.map((x) => x.label)).toEqual(["1900", "1925", "1950", "1975", "2000", "2025"]);
    const quarters = timeTicks(
      new Date("2026-01-15T00:00:00Z"),
      new Date("2026-12-27T00:00:00Z"),
      6,
    );
    expect(quarters.map((x) => x.t.getUTCMonth())).toEqual([3, 6, 9]);
  });

  it("reads points and buckets as one shape", () => {
    const ls = lines({
      variable: "temperature_c",
      unit: "°C",
      kind: "observations",
      start: hour(0),
      end: hour(3),
      buckets: 300,
      series: [
        {
          station: "KPAE",
          n: 2,
          points: [
            { t: hour(0), v: 1 },
            { t: hour(2), v: 3 },
          ],
          buckets: null,
        },
        {
          station: "C1035",
          n: 20,
          points: null,
          buckets: [{ t: hour(1), min: 0, max: 4, mean: 2, first: 1, last: 3, n: 20 }],
        },
      ],
    });
    expect(ls[0].samples).toEqual([
      { t: Date.parse(hour(0)), lo: 1, mean: 1, hi: 1, n: 1 },
      { t: Date.parse(hour(2)), lo: 3, mean: 3, hi: 3, n: 1 },
    ]);
    expect(ls[1].samples[0]).toEqual({ t: Date.parse(hour(1)), lo: 0, mean: 2, hi: 4, n: 20 });
    expect(times(ls)).toEqual([0, 1, 2].map((h) => Date.parse(hour(h))));
    expect(nearest(ls[0].samples, Date.parse(hour(1)) - 1)?.mean).toBe(1);
    expect(nearest(ls[0].samples, Date.parse(hour(1)) + 1)?.mean).toBe(3);
    expect(nearest([], 0)).toBeNull();
  });

  it.each([
    ["°C", "US", 10, "50.0 °F"],
    ["°C", "Metric", 10, "10.0 °C"],
    ["m/s", "US", 10, "22.4 mph"],
    ["mm", "US", 25.4, "1.00 in"],
    ["hPa", "US", 1013.25, "29.92 inHg"],
    ["m", "US", 16093.44, "10.0 mi"],
    ["m", "Metric", 16000, "16.0 km"],
    ["%", "US", 81.4, "81 %"],
    ["°", "Metric", 225, "225 °"],
  ] as const)("%s in %s: %d is %s", (unit, units, v, text) => {
    expect(format(v, converter(unit, units))).toBe(text);
  });
});
