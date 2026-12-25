import { describe, expect, it } from "vitest";
import { celsiusToFahrenheit, formatSpeed, formatTemperature } from "./format";

describe("formatTemperature", () => {
  it.each([
    [0, "F", "32°F"],
    [100, "F", "212°F"],
    [-40, "F", "-40°F"],
    [8.4, "C", "8°C"],
    [-0.2, "C", "0°C"],
  ] as const)("formats %s °C as %s → %s", (celsius, unit, expected) => {
    expect(formatTemperature(celsius, unit)).toBe(expected);
  });

  it.each([null, undefined, Number.NaN, Number.POSITIVE_INFINITY])("renders %s as missing", (v) => {
    expect(formatTemperature(v)).toBe("—");
  });

  it("is idempotent and never emits NaN across a sweep of finite inputs", () => {
    for (let c = -60; c <= 60; c += 0.37) {
      const once = formatTemperature(c);
      expect(once).not.toContain("NaN");
      expect(formatTemperature(c)).toBe(once);
      expect(once).toMatch(/^-?\d+°F$/);
    }
  });

  it("round-trips the Fahrenheit conversion within rounding", () => {
    for (let c = -50; c <= 50; c += 1.3) {
      expect(((celsiusToFahrenheit(c) - 32) * 5) / 9).toBeCloseTo(c, 9);
    }
  });
});

describe("formatSpeed", () => {
  it.each([
    [10, "mph", "22 mph"],
    [10, "km/h", "36 km/h"],
    [4.4, "m/s", "4 m/s"],
  ] as const)("formats %s m/s in %s", (ms, unit, expected) => {
    expect(formatSpeed(ms, unit)).toBe(expected);
  });

  it("keeps missing gusts missing, never zero", () => {
    expect(formatSpeed(null)).toBe("—");
  });
});
