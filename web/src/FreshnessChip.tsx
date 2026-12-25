import { ageMinutes, ageText, freshness } from "./lib/freshness";

type Props = {
  observedAt: string;
  station: string;
  now: Date;
  failed?: boolean;
};

/** `12 min ago · Port Townsend`, warning-styled and announced once data is stale (TASK-0017). */
export function FreshnessChip({ observedAt, station, now, failed = false }: Props) {
  const minutes = ageMinutes(observedAt, now);
  const state = freshness(minutes);
  return (
    <p className="freshness-chip" data-state={state} role="status" aria-live="polite">
      <span>
        {ageText(minutes)} · {station}
      </span>
      {state === "stale" && <span className="visually-hidden"> (stale)</span>}
      {state !== "fresh" && <span aria-hidden="true"> · {state}</span>}
      {failed && <span> · update failed, showing the last data</span>}
    </p>
  );
}
