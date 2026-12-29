import { useEffect, useRef, useState, type KeyboardEvent, type PointerEvent } from "react";
import type { ForecastHour, SkyDay } from "../api/readModels";
import { WeatherIcon } from "../icons/WeatherIcon";
import { hourLabel, linearScale, linePath, niceDomain, nightIntervals } from "../lib/chart";
import { conditionFromHour } from "../lib/conditions";
import { feelsLikeC } from "../lib/feelsLike";
import { prefersReducedMotion } from "../lib/motion";
import { msToMph, temperatureValue, type UnitSystem } from "../lib/units";
import { ChartFrame } from "../ChartLabels";
import type { Label } from "../lib/chartLabels";
import {
  arrowScale,
  H,
  intensity,
  labelEvery,
  plotEdges,
  RAIN,
  rainTop,
  TEMP,
  W,
  WIND,
} from "./layout";

type Props = {
  hours: ForecastHour[];
  /** The slider's accessible name. */
  label?: string;
  days: SkyDay[];
  units: UnitSystem;
  now: Date;
  index: number;
  valueText: string;
  onKeyDown: (e: KeyboardEvent) => void;
  onPointer: (e: PointerEvent<SVGSVGElement>) => void;
};

const ARROW = 11; // full arrow length in viewBox units

/** Width in CSS px, for thinning the axis labels on a narrow phone. */
function useWidth() {
  const ref = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(0);
  useEffect(() => {
    const el = ref.current;
    if (!el || typeof ResizeObserver === "undefined") return;
    const ro = new ResizeObserver(([e]) => setWidth(e.contentRect.width));
    ro.observe(el);
    return () => ro.disconnect();
  }, []);
  return [ref, width] as const;
}

/** Ease the crosshair to `target`, with rAF only while it moves and never under reduced motion. */
function useCrosshair(target: number) {
  const line = useRef<SVGLineElement>(null);
  const shown = useRef<number | null>(null);
  useEffect(() => {
    const el = line.current;
    if (!el) return;
    const set = (v: number) => {
      shown.current = v;
      el.setAttribute("x1", String(v));
      el.setAttribute("x2", String(v));
    };
    const from = shown.current;
    if (from === null || prefersReducedMotion() || typeof requestAnimationFrame !== "function") {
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
  return line;
}

/** The 48-hour meteogram (TASK-0066): temperature, rain and wind rows over civil night. */
export function Meteogram(p: Props) {
  const { hours, units } = p;
  const n = hours.length;
  const [box, width] = useWidth();
  const [left, right] = plotEdges(width);
  const x = linearScale([0, Math.max(1, n - 1)], [left, right]);
  const step = n > 1 ? (right - left) / (n - 1) : right - left;
  const temp = (c: number | null) => (c === null ? null : temperatureValue(c, units));
  const temps = hours.map((h) => temp(h.temperature_c));
  const feels = hours.map((h) =>
    temp(feelsLikeC(h.temperature_c, h.wind_speed_ms, h.humidity_pct)),
  );
  const tempDomain = niceDomain([...temps, ...feels], 2, 5);
  const yTemp = linearScale(tempDomain, [TEMP[1], TEMP[0]]);
  const mm = hours.map((h) => h.precip_mm);
  const yMm = linearScale([0, rainTop(mm)], [RAIN[1], RAIN[0]]);
  const yPop = linearScale([0, 100], [RAIN[1], RAIN[0]]);
  const speed = (ms: number | null) => (ms === null ? null : units === "US" ? msToMph(ms) : ms);
  const topWind = Math.max(1, ...hours.map((h) => speed(h.wind_gust_ms ?? h.wind_speed_ms) ?? 0));

  const startMs = n ? Date.parse(hours[0].valid_at) : 0;
  const endMs = n ? Date.parse(hours[n - 1].valid_at) : 0;
  const xTime = linearScale([startMs, Math.max(endMs, startMs + 1)], [left, right]);
  const nights = n ? nightIntervals(p.days, startMs, endMs, true) : [];
  const nowMs = p.now.getTime();
  const crosshair = useCrosshair(n ? x(p.index) : left);

  const tempLine = linePath(temps, x, yTemp);
  const firstAt = temps.findIndex((t) => t !== null);
  const lastAt = temps.length - 1 - [...temps].reverse().findIndex((t) => t !== null);
  const area =
    firstAt >= 0
      ? `${tempLine} L${x(lastAt).toFixed(1)},${TEMP[1]} L${x(firstAt).toFixed(1)},${TEMP[1]} Z`
      : "";
  const every = labelEvery(width);
  const night = (h: ForecastHour) =>
    nights.some((nt) => Date.parse(h.valid_at) >= nt.start && Date.parse(h.valid_at) < nt.end);

  const labels: Label[] = [
    ...[tempDomain[0], (tempDomain[0] + tempDomain[1]) / 2, tempDomain[1]].map((v): Label => ({
      key: `temp-${v}`,
      x: 0,
      y: yTemp(v),
      text: `${Math.round(v)}°`,
      className: "chart-axis",
      minor: true,
      anchor: "start",
      align: "middle",
    })),
    {
      key: "pop-top",
      x: W,
      y: RAIN[0],
      text: "100%",
      className: "chart-axis",
      minor: true,
      anchor: "end",
      align: "top",
    },
    {
      key: "pop-zero",
      x: W,
      y: RAIN[1],
      text: "0%",
      className: "chart-axis",
      minor: true,
      anchor: "end",
    },
    ...hours.flatMap((h, i): Label[] =>
      i % every === 0
        ? [
            {
              key: h.valid_at,
              x: x(i),
              y: H,
              text: hourLabel(h.valid_at),
              className: "chart-hour",
            },
          ]
        : [],
    ),
  ];
  return (
    <div ref={box} className="meteogram">
      <div className="meteogram-icons" aria-hidden="true">
        {hours.map((h, i) =>
          i % 3 === 0 ? (
            <span key={h.valid_at} style={{ left: `${(x(i) / W) * 100}%` }} data-hour={h.valid_at}>
              <WeatherIcon name={conditionFromHour(h)} night={night(h)} />
            </span>
          ) : null,
        )}
      </div>
      <div
        className="next48-chart"
        tabIndex={0}
        role="slider"
        aria-label={p.label ?? "Hour of the next 48 hours"}
        aria-valuemin={0}
        aria-valuemax={n - 1}
        aria-valuenow={p.index}
        aria-valuetext={p.valueText}
        onKeyDown={p.onKeyDown}
      >
        <ChartFrame viewW={W} viewH={H} labels={labels}>
          <svg
            viewBox={`0 0 ${W} ${H}`}
            preserveAspectRatio="none"
            aria-hidden="true"
            onPointerDown={(e) => {
              e.currentTarget.setPointerCapture?.(e.pointerId);
              p.onPointer(e);
            }}
            onPointerMove={p.onPointer}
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
            <path d={area} className="chart-temp-area" />
            <path d={linePath(feels, x, yTemp)} className="chart-feels" />
            <path d={tempLine} className="chart-temp" pathLength={1} data-draw="" />
            {hours.map((h, i) => {
              const level = intensity(h.precip_mm);
              if (level === 0) return null;
              const top = yMm(Math.min(h.precip_mm!, rainTop(mm)));
              const w = Math.max(2, step * 0.7);
              return (
                <rect
                  key={h.valid_at}
                  className={`chart-rain chart-rain-${level}`}
                  data-hour={h.valid_at}
                  data-level={level}
                  x={x(i) - w / 2}
                  y={top}
                  width={w}
                  height={Math.max(1, RAIN[1] - top)}
                />
              );
            })}
            <path
              d={linePath(
                hours.map((h) => h.precip_probability_pct),
                x,
                yPop,
              )}
              className="chart-pop"
            />
            {hours.map((h, i) => {
              if (i % 3 !== 0 || h.wind_dir_deg === null) return null;
              const len = ARROW * arrowScale(speed(h.wind_speed_ms), topWind);
              const gust = ARROW * arrowScale(speed(h.wind_gust_ms), topWind);
              const mid = (WIND[0] + WIND[1]) / 2;
              return (
                <g
                  key={h.valid_at}
                  className="chart-arrow"
                  data-scale={(len / ARROW).toFixed(2)}
                  transform={`translate(${x(i).toFixed(1)} ${mid}) rotate(${(h.wind_dir_deg + 180) % 360})`}
                >
                  {h.wind_gust_ms !== null && gust > len && (
                    <line className="chart-gust-tick" x1={-2} x2={2} y1={-gust} y2={-gust} />
                  )}
                  <path d={`M0 ${-len} L3 ${len * 0.4} L0 ${len * 0.15} L-3 ${len * 0.4} Z`} />
                </g>
              );
            })}
            {nowMs >= startMs && nowMs <= endMs && (
              <line
                className="chart-now"
                data-at={p.now.toISOString()}
                x1={xTime(nowMs)}
                x2={xTime(nowMs)}
                y1={0}
                y2={WIND[1]}
              />
            )}
            <line ref={crosshair} y1={0} y2={WIND[1]} className="chart-crosshair" />
          </svg>
        </ChartFrame>
      </div>
    </div>
  );
}
