import { describe, expect, it } from "vitest";
import { exportHref } from "./api";
import { pick, type Line } from "./seriesData";

const s = (t: number) => ({ t, lo: 1, mean: 1, hi: 1, n: 1 });

describe("US-0079 picking a record and the export link", () => {
  it("opens the nearest raw point across stations, never a bucket", () => {
    const ls: Line[] = [
      { station: "KPAE", raw: true, samples: [s(0), s(100), s(200)] },
      { station: "KNUW", raw: true, samples: [s(140)] },
      { station: "C1035", raw: false, samples: [s(149)] },
    ];
    expect(pick(ls, 90)).toEqual({ station: "KPAE", t: 100 });
    expect(pick(ls, 135)).toEqual({ station: "KNUW", t: 140 });
    expect(pick(ls, 150)).toEqual({ station: "KNUW", t: 140 });
    expect(pick(ls, 120)).toEqual({ station: "KPAE", t: 100 }); // ties keep the first
    expect(pick([ls[2]], 149)).toBeNull();
    expect(pick([{ station: "X", raw: true, samples: [] }], 5)).toBeNull();
  });

  it("carries the variable, every station and the window", () => {
    const href = exportHref({
      variable: "daily.precip_mm",
      stations: ["era5", "KPAE"],
      from: new Date("2026-01-01T00:00:00Z"),
      to: new Date("2026-02-01T00:00:00Z"),
    });
    expect(href).toBe(
      "/api/v1/export.csv?variable=daily.precip_mm&from=2026-01-01T00%3A00%3A00.000Z" +
        "&to=2026-02-01T00%3A00%3A00.000Z&station=era5&station=KPAE",
    );
  });
});
