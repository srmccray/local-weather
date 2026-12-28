import type { ReactNode } from "react";
import { useEffect, useRef, useState } from "react";
import { thinLabels, type Label } from "./lib/chartLabels";

type Props = { viewW: number; viewH: number; labels: Label[]; children: ReactNode };

/**
 * An SVG chart with its labels as HTML on top (TASK-0095): the labels keep LABEL_PX whatever
 * the chart's drawn width, and labels that would collide are thinned.
 */
export function ChartFrame({ viewW, viewH, labels, children }: Props) {
  const ref = useRef<HTMLDivElement>(null);
  const [size, setSize] = useState({ width: 0, height: 0 });
  // The observer re-renders only when the size really changes.
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const update = (width: number, height: number) =>
      setSize((prev) =>
        prev.width === width && prev.height === height ? prev : { width, height },
      );
    const r = el.getBoundingClientRect();
    update(r.width, r.height);
    if (typeof ResizeObserver === "undefined") return;
    const ro = new ResizeObserver(([e]) => update(e.contentRect.width, e.contentRect.height));
    ro.observe(el);
    return () => ro.disconnect();
  }, []);
  return (
    <div className="chart-frame" ref={ref}>
      {children}
      <div className="chart-labels" aria-hidden="true">
        {thinLabels(labels, { viewW, viewH, widthPx: size.width, heightPx: size.height }).map(
          (l) => (
            <span
              key={l.key}
              className={`chart-label ${l.className}`}
              data-anchor={l.anchor ?? "middle"}
              data-align={l.align ?? "baseline"}
              style={{ left: `${(l.x / viewW) * 100}%`, top: `${(l.y / viewH) * 100}%` }}
            >
              {l.text}
            </span>
          ),
        )}
      </div>
    </div>
  );
}
