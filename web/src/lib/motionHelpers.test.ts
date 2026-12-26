import { describe, expect, it, vi } from "vitest";
import { easeOut } from "./useTween";
import { staggerIndex } from "./useReveal";
import { withViewTransition } from "./viewTransition";

describe("motion helpers (TASK-0068)", () => {
  it("eases out from 0 to 1, monotonically", () => {
    expect(easeOut(0)).toBe(0);
    expect(easeOut(1)).toBe(1);
    const xs = [0.1, 0.3, 0.5, 0.7, 0.9].map(easeOut);
    xs.forEach((x, i) => i && expect(x).toBeGreaterThan(xs[i - 1]));
    expect(easeOut(0.5)).toBeGreaterThan(0.5);
  });

  it("staggers by position within the grid", () => {
    const grid = document.createElement("div");
    const cards = [1, 2, 3].map(() => grid.appendChild(document.createElement("section")));
    expect(cards.map(staggerIndex)).toEqual([0, 1, 2]);
    expect(staggerIndex(document.createElement("section"))).toBe(0);
  });

  it("applies the update directly where view transitions are unsupported", () => {
    const update = vi.fn();
    withViewTransition(update);
    expect(update).toHaveBeenCalledOnce();
  });

  it("wraps the update in a view transition where supported", () => {
    const start = vi.fn((cb: () => void) => cb());
    Object.assign(document, { startViewTransition: start });
    const update = vi.fn();
    withViewTransition(update);
    expect(start).toHaveBeenCalledOnce();
    expect(update).toHaveBeenCalledOnce();
    delete (document as { startViewTransition?: unknown }).startViewTransition;
  });
});
