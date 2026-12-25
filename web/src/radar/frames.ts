/** Pure radar maths for the RainViewer loop (TASK-0023): frames, Web Mercator, playback. */

export const INDEX_URL = "https://api.rainviewer.com/public/weather-maps.json";
export const TILE_HOST = "https://tilecache.rainviewer.com";
/** RainViewer caps zoom at 7; at z7 one 512 px tile covers the whole Whidbey view. */
export const ZOOM = 7;
export const TILE = 512;
/** Universal Blue, the only colour scheme left; smoothed, no snow. */
export const SCHEME = 2;
export const OPTIONS = "1_1";
export const FRAME_MS = 500;
export const HOLD_MS = 1500;
export const REFRESH_MS = 10 * 60_000;

/** West, south, east, north: the crop, the same as ``coast.json``'s bbox. */
export const VIEW = { west: -123.2, south: 47.6, east: -121.9, north: 48.6 } as const;
export const GREENBANK = { lat: 48.09, lon: -122.58 } as const;
/** KATX, the NWS radar on Camano Island. */
export const KATX = { lat: 48.1946, lon: -122.4957 } as const;

export type Frame = { time: number; path: string };
export type RadarIndex = { host: string; frames: Frame[] };

/** The index's past frames, sorted by time with duplicate times dropped. Never throws. */
export function parseIndex(body: unknown): RadarIndex {
  const doc = (body ?? {}) as { host?: unknown; radar?: { past?: unknown } };
  const host =
    typeof doc.host === "string" && doc.host.startsWith("https://") ? doc.host : TILE_HOST;
  const past = Array.isArray(doc.radar?.past) ? (doc.radar.past as unknown[]) : [];
  const valid = past.filter(
    (f): f is Frame =>
      typeof (f as Frame)?.time === "number" &&
      Number.isFinite((f as Frame).time) &&
      typeof (f as Frame)?.path === "string" &&
      (f as Frame).path.startsWith("/"),
  );
  const sorted = [...valid].sort((a, b) => a.time - b.time);
  const frames = sorted.filter((f, i) => i === 0 || f.time !== sorted[i - 1].time);
  return { host, frames: frames.map((f) => ({ time: f.time, path: f.path })) };
}

/** One frame's tile: ``{host}{path}/512/{z}/{x}/{y}/{scheme}/{options}.png``. */
export function tileUrl(host: string, frame: Frame, tile: Tile, z = ZOOM): string {
  return `${host}${frame.path}/${TILE}/${z}/${tile.x}/${tile.y}/${SCHEME}/${OPTIONS}.png`;
}

export type Pixel = { x: number; y: number };
export type Tile = { x: number; y: number };

/** World pixel at zoom ``z`` (512 px tiles). */
export function project(lat: number, lon: number, z = ZOOM): Pixel {
  const size = TILE * 2 ** z;
  const phi = (lat * Math.PI) / 180;
  return {
    x: ((lon + 180) / 360) * size,
    y: ((1 - Math.log(Math.tan(phi) + 1 / Math.cos(phi)) / Math.PI) / 2) * size,
  };
}

export function unproject(p: Pixel, z = ZOOM): { lat: number; lon: number } {
  const size = TILE * 2 ** z;
  const n = Math.PI * (1 - (2 * p.y) / size);
  return { lat: (Math.atan(Math.sinh(n)) * 180) / Math.PI, lon: (p.x / size) * 360 - 180 };
}

export function tileFor(lat: number, lon: number, z = ZOOM): Tile {
  const p = project(lat, lon, z);
  return { x: Math.floor(p.x / TILE), y: Math.floor(p.y / TILE) };
}

/** A point in ``tile``'s own pixels (0..512 inside it). */
export function local(lat: number, lon: number, tile: Tile, z = ZOOM): Pixel {
  const p = project(lat, lon, z);
  return { x: p.x - tile.x * TILE, y: p.y - tile.y * TILE };
}

export type Crop = { x: number; y: number; width: number; height: number };

/** The view inside the tile, in the tile's pixels. */
export function crop(tile: Tile, view = VIEW, z = ZOOM): Crop {
  const nw = local(view.north, view.west, tile, z);
  const se = local(view.south, view.east, tile, z);
  return { x: nw.x, y: nw.y, width: se.x - nw.x, height: se.y - nw.y };
}

/** The tile under the view's centre. */
export const VIEW_TILE = tileFor((VIEW.north + VIEW.south) / 2, (VIEW.west + VIEW.east) / 2);

/** Metres per pixel at ``lat`` (512 px tiles). */
export function metresPerPixel(lat: number, z = ZOOM): number {
  return (40_075_016.686 * Math.cos((lat * Math.PI) / 180)) / (TILE * 2 ** z);
}

/** How long frame ``index`` of ``count`` stays up: longer on the newest. */
export const delay = (index: number, count: number) => (index >= count - 1 ? HOLD_MS : FRAME_MS);

export const nextIndex = (index: number, count: number) => (count === 0 ? 0 : (index + 1) % count);
