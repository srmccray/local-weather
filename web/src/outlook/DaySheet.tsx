import { useEffect, useMemo, useRef, type KeyboardEvent, type PointerEvent } from "react";
import type { DayPart, ForecastDay } from "../api/readModels";
import { useDialog } from "../AlertDialog";
import { useAlmanacDays } from "../ThemeContext";
import { useUnits } from "../UnitsContext";
import { clockTime } from "../lib/time";
import { height } from "../lib/units";
import { readout } from "../meteogram/layout";
import { Meteogram } from "../meteogram/Meteogram";
import { useScrub } from "../meteogram/useScrub";
import { useReadModel } from "../useReadModel";
import { almanacOn, chartable, dayTitle, hoursOn, stepDay, swipeStep, tidesOn } from "./dayData";
import { useHourly } from "../forecast/ForecastSourceContext";

type Props = {
  days: ForecastDay[];
  /** The open day's index, or null when closed. */
  index: number | null;
  onIndex: (i: number) => void;
  onClose: (i: number) => void;
};

function Narrative({ part }: { part: DayPart | null }) {
  if (!part) return null;
  return (
    <div className="outlook-part">
      <h3>{part.name}</h3>
      <p>{part.detailed}</p>
    </div>
  );
}

/** One day in detail (TASK-0070): its hours, narrative, sun and tides, in a sheet. */
export function DaySheet({ days, index, onIndex, onClose }: Props) {
  const dialog = useDialog();
  const hourly = useHourly().data;
  const tides = useReadModel("tides.json").data;
  const almanac = useAlmanacDays();
  const { units } = useUnits();
  const open = index !== null;
  const i = index ?? 0;
  const day = days[i];
  const hours = useMemo(() => (hourly && day ? hoursOn(hourly.hours, day.day) : []), [hourly, day]);
  const scrub = useScrub(hours.length, (j) => readout(hours[j], units));
  const start = useRef<{ x: number; y: number } | null>(null);

  // Open and close the native dialog with the index; the close event reports Escape too.
  useEffect(() => {
    const el = dialog.ref.current;
    if (!el) return;
    if (open && !el.open) dialog.open();
    if (!open && el.open) dialog.close();
  }, [open, dialog]);
  useEffect(() => {
    const el = dialog.ref.current;
    if (!el) return;
    const closed = () => onClose(i);
    el.addEventListener("close", closed);
    return () => el.removeEventListener("close", closed);
  }, [dialog.ref, onClose, i]);

  // Closed, the dialog stays mounted but empty, so its charts cost nothing and match nothing.
  if (!day || !open)
    return <dialog ref={dialog.ref} className="day-sheet" aria-label="Day detail" />;

  const go = (by: number) => {
    const to = stepDay(i, by, days.length);
    if (to !== i) onIndex(to);
  };
  const onKeyDown = (e: KeyboardEvent) => {
    // The chart's own slider uses the arrows for hours.
    if ((e.target as Element).closest(".next48-chart")) return;
    if (e.key === "ArrowRight") go(1);
    else if (e.key === "ArrowLeft") go(-1);
    else return;
    e.preventDefault();
  };
  const onPointerDown = (e: PointerEvent) => {
    start.current = (e.target as Element).closest(".next48-chart")
      ? null
      : { x: e.clientX, y: e.clientY };
  };
  const onPointerUp = (e: PointerEvent) => {
    if (!start.current) return;
    const step = swipeStep(e.clientX - start.current.x, e.clientY - start.current.y);
    start.current = null;
    if (step) go(step);
  };

  const sky = almanacOn(almanac, day.day);
  const marks = tides ? tidesOn(tides.extremes, day.day) : [];
  const title = dayTitle(day.day);

  return (
    <dialog
      ref={dialog.ref}
      className="day-sheet"
      aria-labelledby="day-sheet-title"
      data-day={day.day}
      onKeyDown={onKeyDown}
      onPointerDown={onPointerDown}
      onPointerUp={onPointerUp}
    >
      <span className="day-sheet-handle" aria-hidden="true" />
      <div className="day-sheet-head">
        <button type="button" onClick={() => go(-1)} disabled={i === 0} aria-label="Previous day">
          ‹
        </button>
        <h2 id="day-sheet-title">{title}</h2>
        <button
          type="button"
          onClick={() => go(1)}
          disabled={i === days.length - 1}
          aria-label="Next day"
        >
          ›
        </button>
        <button type="button" className="day-sheet-close" onClick={() => dialog.close()}>
          Close
        </button>
      </div>
      <section aria-label="Hourly">
        {chartable(hours) ? (
          <>
            <Meteogram
              hours={hours}
              days={almanac}
              units={units}
              now={new Date()}
              index={scrub.index}
              valueText={readout(hours[scrub.index], units)}
              onKeyDown={scrub.onKeyDown}
              onPointer={scrub.onPointer}
              label={`Hour of ${title}`}
            />
            <p className="next48-readout">{readout(hours[scrub.index], units)}</p>
          </>
        ) : (
          <p className="day-sheet-note">Hourly detail starts closer to the day.</p>
        )}
      </section>
      <Narrative part={day.day_period} />
      <Narrative part={day.night_period} />
      {!day.day_period && !day.night_period && <p>No NWS narrative for this day yet.</p>}
      <dl className="day-sheet-facts">
        <div>
          <dt>Sunrise</dt>
          <dd>{clockTime(sky?.sun.sunrise ?? null)}</dd>
        </div>
        <div>
          <dt>Sunset</dt>
          <dd>{clockTime(sky?.sun.sunset ?? null)}</dd>
        </div>
      </dl>
      <h3>Tides</h3>
      {marks.length ? (
        <ul className="day-sheet-tides">
          {marks.map((m) => (
            <li key={m.time}>
              <strong>{m.kind === "high" ? "High" : "Low"}</strong> {clockTime(m.time)},{" "}
              {height(m.height_m, units)}
              {m.king && <span className="tide-king"> King tide</span>}
            </li>
          ))}
        </ul>
      ) : (
        <p className="day-sheet-note">No tide predictions for this day.</p>
      )}
    </dialog>
  );
}
