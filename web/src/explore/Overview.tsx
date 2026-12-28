import { useRef, useState, type KeyboardEvent, type PointerEvent } from "react";
import { linearScale, niceDomain } from "../lib/chart";
import { dragWindow, keyMove, type Window } from "./brush";
import type { Line } from "./seriesData";

const H = 44;
const LEFT = 48;
const RIGHT_PAD = 60;
export const MIN_WINDOW = 0.01;

const day = new Intl.DateTimeFormat("en-US", {
  month: "short",
  day: "numeric",
  year: "numeric",
  timeZone: "America/Los_Angeles",
});

/** The whole range with a brush over the window the panel shows (TASK-0077). */
export function Overview({
  lines,
  from,
  to,
  width,
  window: w,
  onWindow,
}: {
  lines: Line[];
  from: Date;
  to: Date;
  width: number;
  window: Window;
  onWindow: (w: Window) => void;
}) {
  const right = Math.max(LEFT + 40, width - RIGHT_PAD);
  const x = linearScale([0, 1], [LEFT, right]);
  const span = to.getTime() - from.getTime();
  const tx = linearScale([from.getTime(), to.getTime()], [LEFT, right]);
  const values = lines.flatMap((l) => l.samples.map((s) => s.mean));
  const y = linearScale(niceDomain(values, 0, 1), [H - 4, 4]);
  const [drag, setDrag] = useState<Window | null>(null);
  const start = useRef<number | null>(null);
  const shown = drag ?? w;

  const frac = (e: PointerEvent<SVGSVGElement>) => {
    const box = e.currentTarget.getBoundingClientRect();
    const px = ((e.clientX - box.left) / box.width) * width;
    return Math.min(1, Math.max(0, (px - LEFT) / (right - LEFT)));
  };
  const onDown = (e: PointerEvent<SVGSVGElement>) => {
    start.current = frac(e);
    e.currentTarget.setPointerCapture?.(e.pointerId);
  };
  const onMove = (e: PointerEvent<SVGSVGElement>) => {
    if (start.current !== null) setDrag(dragWindow(start.current, frac(e), MIN_WINDOW));
  };
  const onUp = (e: PointerEvent<SVGSVGElement>) => {
    const begin = start.current;
    if (begin === null) return;
    const end = frac(e);
    start.current = null;
    setDrag(null);
    if (Math.abs(end - begin) >= MIN_WINDOW) onWindow(dragWindow(begin, end, MIN_WINDOW));
  };
  const onKey = (e: KeyboardEvent<SVGRectElement>) => {
    const next = keyMove(w, e.key, e.shiftKey, MIN_WINDOW);
    if (next) {
      e.preventDefault();
      onWindow(next);
    }
  };
  const at = (f: number) => day.format(new Date(from.getTime() + f * span));

  return (
    <svg
      className="explore-overview"
      viewBox={`0 0 ${width} ${H}`}
      width={width}
      height={H}
      onPointerDown={onDown}
      onPointerMove={onMove}
      onPointerUp={onUp}
      aria-label="Overview of the whole range"
    >
      {lines.map((l, i) => (
        <path
          key={l.station}
          className={`explore-overview-line station-${i}`}
          d={l.samples
            .map((s, j) => `${j ? "L" : "M"}${tx(s.t).toFixed(1)} ${y(s.mean).toFixed(1)}`)
            .join("")}
        />
      ))}
      <rect
        className="explore-brush"
        x={x(shown[0])}
        y={1}
        width={Math.max(2, x(shown[1]) - x(shown[0]))}
        height={H - 2}
        tabIndex={0}
        role="slider"
        aria-label="Shown window"
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={Math.round(shown[0] * 100)}
        aria-valuetext={`${at(shown[0])} to ${at(shown[1])}`}
        aria-keyshortcuts="ArrowLeft ArrowRight Shift+ArrowLeft Shift+ArrowRight Home End"
        onKeyDown={onKey}
      />
    </svg>
  );
}
