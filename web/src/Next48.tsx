import { useEffect, useMemo, useRef, useState, type KeyboardEvent, type PointerEvent } from "react";
import { prefersReducedMotion } from "./lib/motion";
import { useTheme } from "./ThemeContext";
import { useUnits } from "./UnitsContext";
import {
  bars,
  hourLabel,
  indexAt,
  linearScale,
  linePath,
  nextRain,
  niceDomain,
  nightIntervals,
  upcomingHours,
} from "./lib/chart";
import { compass, mmToIn, msToMph, temperatureValue, type UnitSystem } from "./lib/units";
import { useReadModel } from "./useReadModel";
import type { ForecastHour } from "./api/readModels";

const W = 720;
const LEFT = 36;
const RIGHT = W - 12;
const TEMP = [12, 142] as const; // top and bottom of the temperature panel
const RAIN = [150, 200] as const;
const WIND = [208, 252] as const;
const H = 264;
const QPF_LABEL_MM = 0.254; // 0.01 in

const reducedMotion = prefersReducedMotion;

function windValue(ms: number, units: UnitSystem) {
  return units === "US" ? msToMph(ms) : ms;
}

function readout(h: ForecastHour, units: UnitSystem): string {
  const deg = units === "US" ? "°F" : "°C";
  const speedUnit = units === "US" ? "mph" : "m/s";
  const temp =
    h.temperature_c === null
      ? "—"
      : `${Math.round(temperatureValue(h.temperature_c, units))} ${deg}`;
  const rain = `rain ${h.precip_probability_pct ?? 0}%`;
  const wind =
    h.wind_speed_ms === null
      ? "wind —"
      : `wind ${compass(h.wind_dir_deg)} ${Math.round(windValue(h.wind_speed_ms, units))}` +
        (h.wind_gust_ms !== null
          ? ` gusting ${Math.round(windValue(h.wind_gust_ms, units))}`
          : "") +
        ` ${speedUnit}`;
  return `${hourLabel(h.valid_at)}: ${temp}, ${rain}, ${wind}`;
}

/** The next 48 hours from `hourly.json`, scrubbable by keyboard, pointer and touch (TASK-0018). */
export function Next48() {
  const { data, loading } = useReadModel("hourly.json");
  const { almanac } = useTheme();
  const { units } = useUnits();
  const [index, setIndex] = useState(0);
  const line = useRef<SVGLineElement>(null);
  const shown = useRef<number | null>(null);

  // "Now" is when the document arrived, so the window moves with each refresh.
  const [now, setNow] = useState(() => new Date());
  useEffect(() => setNow(new Date()), [data]);
  const hours = useMemo(() => (data ? upcomingHours(data.hours, now) : []), [data, now]);
  const n = hours.length;
  const x = linearScale([0, Math.max(1, n - 1)], [LEFT, RIGHT]);
  const step = n > 1 ? (RIGHT - LEFT) / (n - 1) : RIGHT - LEFT;

  const temps = hours.map((h) =>
    h.temperature_c === null ? null : temperatureValue(h.temperature_c, units),
  );
  const dews = hours.map((h) =>
    h.dewpoint_c === null ? null : temperatureValue(h.dewpoint_c, units),
  );
  const tempDomain = niceDomain([...temps, ...dews], 2, 5);
  const yTemp = linearScale(tempDomain, [TEMP[1], TEMP[0]]);
  const yRain = linearScale([0, 100], [RAIN[1], RAIN[0]]);
  const winds = hours.map((h) =>
    h.wind_speed_ms === null ? null : windValue(h.wind_speed_ms, units),
  );
  const gusts = hours.map((h) =>
    h.wind_gust_ms === null ? null : windValue(h.wind_gust_ms, units),
  );
  const yWind = linearScale(niceDomain([0, ...winds, ...gusts], 0, 10), [WIND[1], WIND[0]]);

  const startMs = n ? Date.parse(hours[0].valid_at) : 0;
  const endMs = n ? Date.parse(hours[n - 1].valid_at) : 0;
  const xTime = linearScale([startMs, Math.max(endMs, startMs + 1)], [LEFT, RIGHT]);
  const nights = n ? nightIntervals(almanac.data?.days ?? [], startMs, endMs) : [];

  // Ease the crosshair towards the selected hour, with rAF only while it moves.
  const target = n ? x(Math.min(index, n - 1)) : LEFT;
  useEffect(() => {
    const el = line.current;
    if (!el) return;
    const set = (v: number) => {
      shown.current = v;
      el.setAttribute("x1", String(v));
      el.setAttribute("x2", String(v));
    };
    const from = shown.current;
    if (from === null || reducedMotion() || typeof requestAnimationFrame !== "function") {
      set(target);
      return;
    }
    let frame = 0;
    const begin = performance.now();
    const tick = (t: number) => {
      const k = Math.min(1, (t - begin) / 120);
      set(from + (target - from) * (1 - (1 - k) ** 3));
      if (k < 1) frame = requestAnimationFrame(tick);
    };
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [target]);

  if (!data || n === 0) {
    return (
      <section className="card" aria-labelledby="next48-heading" aria-busy={loading}>
        <h3 id="next48-heading">Next 48 hours</h3>
        {!loading && <p>The hourly forecast is unavailable right now.</p>}
      </section>
    );
  }

  const selected = hours[Math.min(index, n - 1)];
  const text = readout(selected, units);
  const move = (i: number) => setIndex(Math.min(n - 1, Math.max(0, i)));
  const onKey = (e: KeyboardEvent) => {
    const to = { ArrowRight: index + 1, ArrowLeft: index - 1, Home: 0, End: n - 1 }[e.key];
    if (to === undefined) return;
    e.preventDefault();
    move(to);
  };
  const onPointer = (e: PointerEvent<SVGSVGElement>) => {
    const box = e.currentTarget.getBoundingClientRect();
    if (box.width === 0) return;
    const vx = ((e.clientX - box.left) / box.width) * W;
    move(indexAt(vx, LEFT, RIGHT, n));
  };

  const rainBars = bars(
    hours.map((h) => h.precip_probability_pct),
    x,
    yRain,
    Math.max(2, step * 0.7),
  );

  return (
    <section className="card next48" aria-labelledby="next48-heading">
      <h3 id="next48-heading">Next 48 hours</h3>
      <p className="next48-caption">{nextRain(hours, now)}</p>
      <div
        className="next48-chart"
        tabIndex={0}
        role="slider"
        aria-label="Hour of the next 48 hours"
        aria-valuemin={0}
        aria-valuemax={n - 1}
        aria-valuenow={Math.min(index, n - 1)}
        aria-valuetext={text}
        onKeyDown={onKey}
      >
        <svg
          viewBox={`0 0 ${W} ${H}`}
          preserveAspectRatio="none"
          aria-hidden="true"
          onPointerDown={(e) => {
            e.currentTarget.setPointerCapture?.(e.pointerId);
            onPointer(e);
          }}
          onPointerMove={onPointer}
        >
          {nights.map((nt) => (
            <rect
              key={nt.start}
              className="chart-night"
              data-start={new Date(nt.start).toISOString()}
              data-end={new Date(nt.end).toISOString()}
              x={xTime(nt.start)}
              width={Math.max(0, xTime(nt.end) - xTime(nt.start))}
              y={0}
              height={H}
            />
          ))}
          {[tempDomain[0], (tempDomain[0] + tempDomain[1]) / 2, tempDomain[1]].map((t) => (
            <text key={t} x={LEFT - 6} y={yTemp(t) + 4} className="chart-axis">
              {Math.round(t)}°
            </text>
          ))}
          <path d={linePath(dews, x, yTemp)} className="chart-dew" />
          <path d={linePath(temps, x, yTemp)} className="chart-temp" pathLength={1} data-draw="" />
          {rainBars.map((b) => {
            const h = hours[b.index];
            return (
              <g key={b.index}>
                <rect
                  className="chart-rain"
                  data-hour={h.valid_at}
                  x={b.x}
                  y={b.y}
                  width={b.width}
                  height={b.height}
                >
                  <title>{`${hourLabel(h.valid_at)}: ${b.value}%`}</title>
                </rect>
                {h.precip_mm !== null && h.precip_mm >= QPF_LABEL_MM && b.index % 2 === 0 && (
                  <text x={x(b.index)} y={b.y - 2} className="chart-qpf">
                    {units === "US" ? mmToIn(h.precip_mm).toFixed(2) : h.precip_mm.toFixed(1)}
                  </text>
                )}
              </g>
            );
          })}
          <path d={linePath(gusts, x, yWind)} className="chart-gust" />
          <path d={linePath(winds, x, yWind)} className="chart-wind" />
          {hours.map((h, i) =>
            i % 3 === 0 && h.wind_dir_deg !== null ? (
              <path
                key={h.valid_at}
                className="chart-arrow"
                d="M0 -5 L3 3 L0 1 L-3 3 Z"
                transform={`translate(${x(i)} ${WIND[1] + 6}) rotate(${(h.wind_dir_deg + 180) % 360})`}
              />
            ) : null,
          )}
          {hours.map((h, i) =>
            i % 6 === 0 ? (
              <text key={h.valid_at} x={x(i)} y={H - 1} className="chart-hour">
                {hourLabel(h.valid_at)}
              </text>
            ) : null,
          )}
          <line ref={line} y1={0} y2={WIND[1]} className="chart-crosshair" />
        </svg>
      </div>
      <p className="next48-readout" aria-live="polite">
        {text}
      </p>
    </section>
  );
}
