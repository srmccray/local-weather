import { describe, expect, it } from "vitest";
import { compass, loadUnits, percent, precipitation, pressure, speed, temperature } from "./units";

describe("units (TASK-0017)", () => {
  it.each([
    [0, "US", "32°F"],
    [-0.2, "Metric", "0°C"],
    [8.3, "US", "47°F"],
    [8.3, "Metric", "8°C"],
    [null, "US", "—"],
  ] as const)("temperature(%s, %s) = %s", (c, u, out) => expect(temperature(c, u)).toBe(out));

  it("formats speed, pressure, precipitation and percent", () => {
    expect(speed(5, "US")).toBe("11 mph");
    expect(speed(5, "Metric")).toBe("5 m/s");
    expect(pressure(1013.25, "US")).toBe("29.92 inHg");
    expect(pressure(1013.25, "Metric")).toBe("1013 hPa");
    expect(precipitation(25.4, "US")).toBe("1.00 in");
    expect(precipitation(2.04, "Metric")).toBe("2.0 mm");
    expect(percent(71.6)).toBe("72%");
    expect([speed(null, "US"), pressure(undefined, "US"), precipitation(NaN, "US")]).toEqual([
      "—",
      "—",
      "—",
    ]);
  });

  it.each([
    [0, "N"],
    [22, "N"],
    [23, "NE"],
    [180, "S"],
    [337, "NW"],
    [338, "N"],
    [-90, "W"],
    [720, "N"],
  ])("compass(%s) = %s", (deg, name) => expect(compass(deg)).toBe(name));

  it("defaults to US and reads Metric only when stored", () => {
    expect(loadUnits({ getItem: () => null })).toBe("US");
    expect(loadUnits({ getItem: () => "Metric" })).toBe("Metric");
    expect(loadUnits({ getItem: () => "bogus" })).toBe("US");
  });
});
