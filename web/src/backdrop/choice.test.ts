import { describe, expect, it } from "vitest";
import { BACKDROP_KEY, readBackdrop, saveBackdrop } from "./choice";

const store = (value: string | null) => ({
  getItem: (k: string) => (k === BACKDROP_KEY ? value : null),
});

describe("US-0091 the saved backdrop", () => {
  it("is Minimal on first visit, and for anything it does not know", () => {
    expect(readBackdrop(store(null))).toBe("minimal");
    expect(readBackdrop(store("radar-glow"))).toBe("minimal");
    expect(readBackdrop(null)).toBe("minimal");
  });

  it("keeps a valid choice", () => {
    expect(readBackdrop(store("live-sky"))).toBe("live-sky");
    expect(readBackdrop(store("minimal"))).toBe("minimal");
  });

  it("survives storage that throws", () => {
    const broken = {
      getItem: () => {
        throw new Error("denied");
      },
      setItem: () => {
        throw new Error("denied");
      },
    };
    expect(readBackdrop(broken)).toBe("minimal");
    expect(() => saveBackdrop(broken, "live-sky")).not.toThrow();
  });

  it("saves under lw_backdrop", () => {
    const saved: Record<string, string> = {};
    saveBackdrop({ setItem: (k, v) => (saved[k] = v) }, "live-sky");
    expect(saved).toEqual({ lw_backdrop: "live-sky" });
  });
});
