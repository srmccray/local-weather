import { useEffect, useState } from "react";
import type { Nowcast, ReadModels } from "../api/readModels";
import { ChartTable } from "../charts/ChartTable";
import { SITE_TZ } from "../lib/time";
import { useUnits } from "../UnitsContext";
import { announceKey, barScale, isStale, nowcastText } from "./text";

const hm = new Intl.DateTimeFormat("en-US", {
  hour: "numeric",
  minute: "2-digit",
  timeZone: SITE_TZ,
});

type Props = { data: ReadModels["nowcast.json"] | null; now?: Date };

/** The next 2 hours under the hero sentence (TASK-0089). Hidden when missing or stale. */
export function NowcastStrip({ data, now = new Date() }: Props) {
  const { units } = useUnits();
  const [announced, setAnnounced] = useState<{ key: string; text: string } | null>(null);
  // A document without a kind (an older collector) or past 45 minutes shows nothing.
  const cast: Nowcast | null =
    data?.kind && !isStale(String(data.generated_at), now) ? (data as Nowcast) : null;
  const text = cast ? nowcastText(cast, now) : "";
  const key = cast ? announceKey(cast) : "";
  useEffect(() => {
    // The first nowcast is set silently; later changes of kind or start are announced.
    if (!key) return;
    setAnnounced((previous) =>
      previous === null || previous.key !== key ? { key, text: previous ? text : "" } : previous,
    );
  }, [key, text]);
  if (!cast) return null;
  const slots = cast.slots ?? [];
  const rate = (mmh: number | null) =>
    mmh === null
      ? "—"
      : units === "US"
        ? `${(mmh / 25.4).toFixed(2)} in/h`
        : `${mmh.toFixed(1)} mm/h`;
  return (
    <div className="nowcast" data-kind={cast.kind}>
      <p className="nowcast-text">{text}</p>
      <p className="visually-hidden" aria-live="polite" data-testid="nowcast-live">
        {announced?.text ?? ""}
      </p>
      {slots.length > 0 && (
        <>
          <ol className="nowcast-bars" aria-hidden="true">
            {slots.map((s) => (
              <li key={s.start}>
                <span
                  className="nowcast-bar"
                  data-rate={s.rate_mmh ?? ""}
                  style={{ transform: `scaleY(${barScale(s.rate_mmh)})` }}
                />
              </li>
            ))}
          </ol>
          <p className="nowcast-axis" aria-hidden="true">
            <span>Now</span>
            <span>+1 h</span>
            <span>+2 h</span>
          </p>
          <ChartTable
            caption="Rain rate, next 2 hours"
            columns={["From", "Rate"]}
            rows={slots.map((s) => ({
              key: s.start,
              cells: [hm.format(new Date(s.start)), rate(s.rate_mmh)],
            }))}
          />
        </>
      )}
    </div>
  );
}
