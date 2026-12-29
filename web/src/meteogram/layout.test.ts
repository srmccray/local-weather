import { describe, expect, it } from "vitest";
import {
  arrowScale,
  clampIndex,
  intensity,
  keyTarget,
  LABEL_ROOM_PX,
  labelEvery,
  LEFT,
  plotEdges,
  rainTop,
  RIGHT,
  W,
} from "./layout";

describe("meteogram layout (TASK-0066)", () => {
  it.each([
    [null, 0],
    [0, 0],
    [-1, 0],
    [0.01, 1],
    [0.49, 1],
    [0.5, 2],
    [2.49, 2],
    [2.5, 3],
    [7.49, 3],
    [7.5, 4],
    [40, 4],
  ])("intensity(%s) = %i", (mm, level) => expect(intensity(mm)).toBe(level));

  it.each([
    [[], 2.5],
    [[null, 0.2], 2.5],
    [[2.6], 3],
    [[7.01, null], 8],
  ])("rainTop(%j) = %s", (mm, top) => expect(rainTop(mm as (number | null)[])).toBe(top));

  it.each([
    [null, 10, 0.4],
    [0, 10, 0.4],
    [5, 10, 0.7],
    [10, 10, 1],
    [20, 10, 1],
    [-3, 10, 0.4],
    [5, 0, 0.4],
  ])("arrowScale(%s, %s) = %s", (s, top, k) => expect(arrowScale(s, top)).toBeCloseTo(k));

  it.each([
    [0, 6],
    [399, 12],
    [400, 6],
    [1200, 6],
  ])("labels every so many hours at %i px", (w, every) => expect(labelEvery(w)).toBe(every));

  it.each([
    ["ArrowRight", 3, 4],
    ["ArrowUp", 3, 4],
    ["ArrowLeft", 3, 2],
    ["ArrowDown", 0, 0],
    ["PageDown", 3, 9],
    ["PageDown", 45, 47],
    ["PageUp", 3, 0],
    ["Home", 20, 0],
    ["End", 2, 47],
  ])("%s from %i goes to %i", (key, from, to) => expect(keyTarget(key, from, 48)).toBe(to));

  it("ignores other keys and clamps to the hours", () => {
    expect(keyTarget("Enter", 3, 48)).toBeUndefined();
    expect(clampIndex(5, 0)).toBe(0);
    expect(clampIndex(-2, 10)).toBe(0);
    expect(clampIndex(12, 10)).toBe(9);
    expect(clampIndex(2.6, 10)).toBe(3);
  });
});

describe("TASK-0129 plotEdges", () => {
  it("keeps the fixed margins on a wide chart, and before the width is known", () => {
    expect(plotEdges(1400)).toEqual([LEFT, RIGHT]);
    // At 1:1 the "100%" label needs 34 px, 4 more than RIGHT's 30 units.
    expect(plotEdges(720)).toEqual([LEFT, W - LABEL_ROOM_PX.right]);
    expect(plotEdges(0)).toEqual([LEFT, RIGHT]);
    expect(plotEdges(Number.NaN)).toEqual([LEFT, RIGHT]);
  });

  it("reserves the labels' pixels on a phone", () => {
    const [left, right] = plotEdges(278);
    expect(left).toBe(Math.ceil((LABEL_ROOM_PX.left * W) / 278));
    expect(right).toBe(W - Math.ceil((LABEL_ROOM_PX.right * W) / 278));
    // In CSS px the margins are at least the labels' room.
    expect((left * 278) / W).toBeGreaterThanOrEqual(LABEL_ROOM_PX.left);
    expect(((W - right) * 278) / W).toBeGreaterThanOrEqual(LABEL_ROOM_PX.right);
  });
});
