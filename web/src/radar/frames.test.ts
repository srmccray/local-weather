import { describe, expect, it } from "vitest";
import recorded from "./weather-maps.fixture.json";
import {
  FRAME_MS,
  GREENBANK,
  HOLD_MS,
  KATX,
  TILE,
  TILE_HOST,
  VIEW,
  VIEW_TILE,
  crop,
  delay,
  local,
  metresPerPixel,
  nextIndex,
  parseIndex,
  project,
  tileFor,
  tileUrl,
  unproject,
} from "./frames";

function rng(seed: number) {
  let s = seed >>> 0;
  return () => {
    s = (s * 1664525 + 1013904223) >>> 0;
    return s / 2 ** 32;
  };
}

describe("radar frames (TASK-0023)", () => {
  it("parses the recorded index: 13 past frames, 10 minutes apart", () => {
    const { host, frames } = parseIndex(recorded);
    expect(host).toBe(TILE_HOST);
    expect(frames).toHaveLength(13);
    expect(frames.slice(1).map((f, i) => f.time - frames[i].time)).toEqual(Array(12).fill(600));
  });

  it("builds a zoom-7 Universal Blue tile URL", () => {
    const frame = { time: 1, path: "/v2/radar/a4e36e4f52e7" };
    expect(tileUrl(TILE_HOST, frame, { x: 20, y: 44 })).toBe(
      "https://tilecache.rainviewer.com/v2/radar/a4e36e4f52e7/512/7/20/44/2/1_1.png",
    );
  });

  it.each([
    [null],
    [{}],
    [{ radar: { past: "nope" } }],
    [{ host: "http://evil.example", radar: { past: [] } }],
  ])("tolerates a bad index %j", (body) => {
    expect(parseIndex(body)).toEqual({ host: TILE_HOST, frames: [] });
  });

  it("sorts, de-duplicates and drops malformed frames (seeded)", () => {
    const r = rng(23);
    for (let k = 0; k < 200; k++) {
      const past = Array.from({ length: Math.floor(r() * 20) }, () => {
        const roll = r();
        if (roll < 0.1) return { time: "x", path: "/p" };
        if (roll < 0.15) return { time: 5, path: "relative" };
        if (roll < 0.2) return { time: Number.NaN, path: "/p" };
        return { time: Math.floor(r() * 10) * 600, path: `/v2/radar/${Math.floor(r() * 99)}` };
      });
      const { frames } = parseIndex({ host: TILE_HOST, radar: { past } });
      for (let i = 1; i < frames.length; i++)
        expect(frames[i].time).toBeGreaterThan(frames[i - 1].time);
      const valid = past.filter(
        (f) => typeof f.time === "number" && Number.isFinite(f.time) && f.path.startsWith("/"),
      );
      expect(new Set(frames.map((f) => f.time))).toEqual(new Set(valid.map((f) => f.time)));
    }
  });

  it("puts the view in tile (20, 44) with Greenbank and KATX inside the crop", () => {
    expect(VIEW_TILE).toEqual({ x: 20, y: 44 });
    expect(tileFor(GREENBANK.lat, GREENBANK.lon)).toEqual(VIEW_TILE);
    const c = crop(VIEW_TILE);
    expect(c.x).toBeGreaterThan(0);
    expect(c.y).toBeGreaterThan(0);
    expect(c.x + c.width).toBeLessThan(TILE);
    expect(c.y + c.height).toBeLessThan(TILE);
    for (const p of [GREENBANK, KATX]) {
      const at = local(p.lat, p.lon, VIEW_TILE);
      expect(at.x).toBeGreaterThan(c.x);
      expect(at.x).toBeLessThan(c.x + c.width);
      expect(at.y).toBeGreaterThan(c.y);
      expect(at.y).toBeLessThan(c.y + c.height);
    }
  });

  it("round-trips lat/lon through pixels within half a pixel (seeded)", () => {
    const r = rng(7);
    for (let k = 0; k < 500; k++) {
      const lat = VIEW.south + r() * (VIEW.north - VIEW.south);
      const lon = VIEW.west + r() * (VIEW.east - VIEW.west);
      const back = unproject(project(lat, lon));
      const again = project(back.lat, back.lon);
      const p = project(lat, lon);
      expect(Math.hypot(again.x - p.x, again.y - p.y)).toBeLessThan(0.5);
      expect(back.lat).toBeCloseTo(lat, 9);
      expect(back.lon).toBeCloseTo(lon, 9);
    }
  });

  it("projects the known corners", () => {
    expect(project(0, -180)).toEqual({ x: 0, y: TILE * 64 });
    expect(project(0, 0).x).toBe(TILE * 64);
    expect(project(85.0511287798, 0).y).toBeCloseTo(0, 3);
    // About 408 m a pixel over Whidbey at z7.
    expect(metresPerPixel(48.09)).toBeCloseTo(408.6, 0);
    expect(metresPerPixel(0)).toBeCloseTo(611.5, 0);
  });

  it.each([
    [0, 13, FRAME_MS],
    [11, 13, FRAME_MS],
    [12, 13, HOLD_MS],
    [0, 1, HOLD_MS],
  ])("frame %i of %i stays %i ms", (i, n, ms) => expect(delay(i, n)).toBe(ms));

  it.each([
    [0, 13, 1],
    [12, 13, 0],
    [0, 0, 0],
    [0, 1, 0],
  ])("after frame %i of %i comes %i", (i, n, next) => expect(nextIndex(i, n)).toBe(next));
});
