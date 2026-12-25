import { describe, expect, it } from "vitest";
import { feelsLikeC, heatIndexF, windChillF } from "./feelsLike";

const fToC = (f: number) => ((f - 32) * 5) / 9;
const mph = (v: number) => v / 2.236936;

describe("feels like (TASK-0017)", () => {
  it("matches the NWS wind chill table", () => {
    expect(Math.round(windChillF(40, 10))).toBe(34);
    expect(Math.round(windChillF(30, 20))).toBe(17);
  });

  it("matches the NWS heat index table", () => {
    expect(Math.round(heatIndexF(90, 50))).toBe(95);
    expect(Math.round(heatIndexF(100, 40))).toBe(109);
    expect(Math.round(heatIndexF(76, 50))).toBe(76); // the simple form below 80
  });

  it("applies wind chill only when cold and windy, heat index only when hot", () => {
    expect(Math.round(feelsLikeC(fToC(40), mph(10), 80)!)).toBe(Math.round(fToC(34)));
    expect(feelsLikeC(fToC(40), mph(2), 80)).toBeCloseTo(fToC(40));
    expect(feelsLikeC(fToC(51), mph(20), 80)).toBeCloseTo(fToC(51));
    expect(feelsLikeC(fToC(70), mph(20), 90)).toBeCloseTo(fToC(70));
    expect(Math.round(feelsLikeC(fToC(90), null, 50)!)).toBe(Math.round(fToC(95)));
    expect(feelsLikeC(fToC(90), null, null)).toBeCloseTo(fToC(90));
    expect(feelsLikeC(null, 5, 50)).toBeNull();
  });
});
