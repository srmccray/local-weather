import { describe, expect, it } from "vitest";
import { clamp, dragWindow, FULL, keyMove, STEP, windowRange, type Window } from "./brush";

const MIN = 0.01;
const close = (a: Window | null, b: Window) => {
  expect(a).not.toBeNull();
  expect(a![0]).toBeCloseTo(b[0], 9);
  expect(a![1]).toBeCloseTo(b[1], 9);
};

describe("US-0077 brush", () => {
  it.each([
    [
      [0.2, 0.4],
      [0.2, 0.4],
    ],
    [
      [-0.1, 0.1],
      [0, 0.2],
    ],
    [
      [0.9, 1.2],
      [0.7, 1],
    ],
    [
      [0.5, 0.5],
      [0.5, 0.51],
    ],
    [
      [-1, 3],
      [0, 1],
    ],
  ] as [Window, Window][])("clamps %j to %j", (w, want) => close(clamp(w, MIN), want));

  it.each([
    ["ArrowRight", false, [0.3, 0.5]],
    ["ArrowLeft", false, [0.1, 0.3]],
    ["ArrowRight", true, [0.2, 0.5]],
    ["ArrowLeft", true, [0.2, 0.3]],
    ["Home", false, [0, 0.2]],
    ["End", false, [0.8, 1]],
  ] as [string, boolean, Window][])("%s (shift %s) moves [0.2, 0.4] to %j", (key, shift, want) =>
    close(keyMove([0.2, 0.4], key, shift, MIN), want),
  );

  it("ignores other keys and never leaves the range", () => {
    expect(keyMove([0.2, 0.4], "Enter", false, MIN)).toBeNull();
    close(keyMove([0.95, 1], "ArrowRight", false, MIN), [0.95, 1]);
    close(keyMove([0, 0.05], "ArrowLeft", false, MIN), [0, 0.05]);
    close(keyMove([0.5, 0.52], "ArrowLeft", true, MIN), [0.5, 0.51]);
    close(keyMove([0.5, 0.95], "ArrowRight", true, MIN), [0.5, 1]);
  });

  it("moving and moving back restores the window, whatever it was", () => {
    for (let a = 0.1; a < 0.8; a += 0.07) {
      const w: Window = [a, Math.min(0.9, a + 0.1)];
      const there = keyMove(w, "ArrowRight", false, MIN)!;
      if (there[1] < 1) close(keyMove(there, "ArrowLeft", false, MIN), w);
      const inside = [...Array(20)].reduce<Window>((x) => keyMove(x, "ArrowRight", false, MIN)!, w);
      expect(inside[0]).toBeGreaterThanOrEqual(0);
      expect(inside[1]).toBeLessThanOrEqual(1 + 1e-12);
      expect(inside[1] - inside[0]).toBeCloseTo(w[1] - w[0], 9);
    }
    expect(STEP).toBe(0.1);
  });

  it("drags either way and maps a window onto the range", () => {
    close(dragWindow(0.6, 0.2, MIN), [0.2, 0.6]);
    close(dragWindow(0.3, 0.3, MIN), [0.3, 0.31]);
    const from = new Date("2026-12-01T00:00:00Z");
    const to = new Date("2026-12-11T00:00:00Z");
    expect(windowRange([0.5, 1], from, to)).toEqual({ from: new Date("2026-12-06T00:00:00Z"), to });
    expect(windowRange(FULL, from, to)).toEqual({ from, to });
  });
});
