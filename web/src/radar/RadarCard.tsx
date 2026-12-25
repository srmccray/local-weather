import { useCallback, useEffect, useState } from "react";
import { ageMinutes, ageText } from "../lib/freshness";
import { clockTime } from "../lib/time";
import coast from "./coast.json";
import {
  GREENBANK,
  INDEX_URL,
  KATX,
  REFRESH_MS,
  VIEW_TILE,
  crop,
  delay,
  local,
  metresPerPixel,
  nextIndex,
  parseIndex,
  tileUrl,
  type RadarIndex,
} from "./frames";

const CROP = crop(VIEW_TILE);
const VIEWBOX = `${CROP.x} ${CROP.y} ${CROP.width} ${CROP.height}`;
const SCALE_KM = 20;
const SCALE_PX = (SCALE_KM * 1000) / metresPerPixel(GREENBANK.lat);
const at = (lat: number, lon: number) => local(lat, lon, VIEW_TILE);
const LAND = (coast.rings as number[][][])
  .map(
    (ring) =>
      "M" +
      ring
        .map(([lon, lat]) => {
          const p = at(lat, lon);
          return `${p.x.toFixed(1)},${p.y.toFixed(1)}`;
        })
        .join("L") +
      "Z",
  )
  .join("");
const reducedMotion = () =>
  window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ?? false;

/** The tile's position so that the crop fills the frame (percentages of the frame). */
const IMAGE_STYLE = {
  width: `${(512 / CROP.width) * 100}%`,
  left: `${(-CROP.x / CROP.width) * 100}%`,
  top: `${(-CROP.y / CROP.height) * 100}%`,
};

function useRadarIndex() {
  const [index, setIndex] = useState<RadarIndex | null>(null);
  const [failed, setFailed] = useState(false);
  const load = useCallback(async (signal?: AbortSignal) => {
    try {
      const response = await fetch(INDEX_URL, {
        signal,
        credentials: "omit",
        referrerPolicy: "no-referrer",
      });
      if (!response.ok) throw new Error(String(response.status));
      const parsed = parseIndex(await response.json());
      if (parsed.frames.length === 0) throw new Error("no frames");
      setIndex(parsed);
      setFailed(false);
    } catch (error) {
      if ((error as Error).name !== "AbortError") setFailed(true);
    }
  }, []);
  useEffect(() => {
    const controller = new AbortController();
    void load(controller.signal);
    const timer = window.setInterval(() => void load(), REFRESH_MS);
    const onVisible = () => document.visibilityState === "visible" && void load();
    document.addEventListener("visibilitychange", onVisible);
    return () => {
      controller.abort();
      window.clearInterval(timer);
      document.removeEventListener("visibilitychange", onVisible);
    };
  }, [load]);
  return { index, failed };
}

/** A RainViewer loop over Whidbey Island on a static coastline (TASK-0023). */
export function RadarCard() {
  const { index, failed } = useRadarIndex();
  const frames = index?.frames ?? [];
  const count = frames.length;
  const [shown, setShown] = useState<number | null>(null);
  const [playing, setPlaying] = useState(() => !reducedMotion());
  const current = shown === null || shown >= count ? count - 1 : shown;
  const urls = index ? frames.map((f) => tileUrl(index.host, f, VIEW_TILE)) : [];
  const key = urls.join(" ");

  // Preload every frame so playback does not flicker.
  useEffect(() => {
    for (const url of key ? key.split(" ") : []) {
      const img = new Image();
      img.referrerPolicy = "no-referrer";
      img.src = url;
    }
  }, [key]);

  useEffect(() => {
    if (!playing || count < 2) return;
    const timer = window.setTimeout(
      () => setShown(nextIndex(current, count)),
      delay(current, count),
    );
    return () => window.clearTimeout(timer);
  }, [playing, current, count]);

  const frame = current >= 0 ? frames[current] : undefined;
  const iso = frame ? new Date(frame.time * 1000).toISOString() : null;
  const when = iso ? `${clockTime(iso)}, ${ageText(ageMinutes(iso, new Date()))}` : "";
  const green = at(GREENBANK.lat, GREENBANK.lon);
  const katx = at(KATX.lat, KATX.lon);
  const barX = CROP.x + 8;
  const barY = CROP.y + CROP.height - 10;

  return (
    <section className="card radar-card" aria-labelledby="radar-heading">
      <h2 id="radar-heading">Radar</h2>
      <div className="radar-frame" style={{ aspectRatio: `${CROP.width} / ${CROP.height}` }}>
        <svg viewBox={VIEWBOX} className="radar-base" aria-hidden="true">
          <path d={LAND} className="radar-land" />
        </svg>
        {frame && (
          <img
            className="radar-image"
            src={urls[current]}
            alt=""
            referrerPolicy="no-referrer"
            style={IMAGE_STYLE}
            data-time={frame.time}
          />
        )}
        <svg
          viewBox={VIEWBOX}
          className="radar-overlay"
          role="img"
          aria-label={
            frame
              ? `Radar over Whidbey Island at ${when}`
              : "Whidbey Island coastline; radar unavailable"
          }
        >
          <path d={LAND} className="radar-coast" />
          <g className="radar-marker">
            <circle cx={green.x} cy={green.y} r={2.5} />
            <text x={green.x + 4} y={green.y + 3}>
              Greenbank
            </text>
          </g>
          <g className="radar-marker radar-katx">
            <rect x={katx.x - 2} y={katx.y - 2} width={4} height={4} />
            <text x={katx.x + 4} y={katx.y - 3}>
              KATX
            </text>
          </g>
          <g className="radar-scale">
            <line x1={barX} x2={barX + SCALE_PX} y1={barY} y2={barY} />
            <text x={barX} y={barY - 3}>
              {SCALE_KM} km
            </text>
          </g>
        </svg>
        {failed && !frame && <p className="radar-unavailable">Radar unavailable</p>}
      </div>
      {count > 0 && (
        <div className="radar-controls">
          <button
            type="button"
            onClick={() => setPlaying((p) => !p)}
            aria-pressed={playing}
            disabled={count < 2}
          >
            {playing ? "Pause" : "Play"}
          </button>
          <input
            type="range"
            min={0}
            max={count - 1}
            value={current}
            aria-label="Radar frame"
            aria-valuetext={when}
            onChange={(e) => {
              setPlaying(false);
              setShown(Number(e.target.value));
            }}
          />
          <span className="radar-time" aria-live={playing ? "off" : "polite"}>
            {when}
          </span>
        </div>
      )}
      <p className="radar-credit">
        <a href="https://www.rainviewer.com/" target="_blank" rel="noreferrer">
          Weather data by RainViewer
        </a>
      </p>
    </section>
  );
}
