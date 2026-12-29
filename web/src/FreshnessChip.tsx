import { useEffect, useId, useRef, useState } from "react";
import { ageMinutes, ageText, freshness } from "./lib/freshness";

type Props = {
  observedAt: string;
  station: string;
  now: Date;
  failed?: boolean;
  /** When the collector last published, to say when the next update is due. */
  generatedAt?: string;
};

const HOUR_MS = 3_600_000;

/** When the next hourly collect should land, in words. */
export function nextUpdate(generatedAt: string | undefined, now: Date): string {
  const at = generatedAt ? Date.parse(generatedAt) : NaN;
  if (Number.isNaN(at)) return "The collector runs hourly.";
  const minutes = Math.round((at + HOUR_MS - now.getTime()) / 60_000);
  if (minutes <= 1) return "The collector runs hourly; the next update is due any minute.";
  return `The collector runs hourly; the next update is due in about ${minutes} min.`;
}

/**
 * "Port Townsend · 12 min ago" with a small dot: calm while fresh, amber once aging, and with
 * the word "stale" once stale (TASK-0017, TASK-0071). A button explains where it comes from.
 */
export function FreshnessChip({ observedAt, station, now, failed = false, generatedAt }: Props) {
  const minutes = ageMinutes(observedAt, now);
  const state = freshness(minutes);
  const id = useId();
  const box = useRef<HTMLDivElement>(null);
  const button = useRef<HTMLButtonElement>(null);
  const [open, setOpen] = useState(false);
  // Escape or a press outside closes it; Escape returns focus to the button.
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key !== "Escape") return;
      setOpen(false);
      button.current?.focus();
    };
    const onDown = (e: PointerEvent) => {
      if (!box.current?.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener("keydown", onKey);
    document.addEventListener("pointerdown", onDown);
    return () => {
      document.removeEventListener("keydown", onKey);
      document.removeEventListener("pointerdown", onDown);
    };
  }, [open]);
  return (
    <div ref={box} className="freshness" data-state={state}>
      <p className="freshness-line" role="status" aria-live="polite">
        <span className="freshness-dot" aria-hidden="true" />
        <span>
          {station} · <span className="freshness-age">{ageText(minutes)}</span>
        </span>
        {state === "stale" && <span className="freshness-stale"> stale</span>}
        {failed && <span> · update failed, showing the last data</span>}
      </p>
      <button
        ref={button}
        type="button"
        className="freshness-why"
        aria-label="About this reading"
        aria-controls={id}
        aria-expanded={open}
        onClick={() => setOpen((o) => !o)}
      >
        ?
      </button>
      <div id={id} className="freshness-panel" hidden={!open}>
        <p>
          Readings come from {station}, the closest station with a recent observation; this one is{" "}
          {ageText(minutes)}.
        </p>
        <p>{nextUpdate(generatedAt, now)}</p>
      </div>
    </div>
  );
}
