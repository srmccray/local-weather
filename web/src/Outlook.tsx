import { useUnits } from "./UnitsContext";
import { WeatherIcon } from "./icons/WeatherIcon";
import { AFD_URL, rangeBar, weekScale } from "./lib/outlook";
import { temperatureValue } from "./lib/units";
import { useReadModel } from "./useReadModel";
import { useCallback, useRef, useState } from "react";
import { DaySheet } from "./outlook/DaySheet";
import { GoodDay } from "./outlook/GoodDay";

const weekday = new Intl.DateTimeFormat("en-US", { weekday: "short", timeZone: "UTC" });

function dayName(iso: string, index: number) {
  if (index === 0) return "Today";
  // ``day`` is a local calendar date; format it as a date, not an instant.
  return weekday.format(new Date(`${iso}T12:00:00Z`));
}

/** Seven days on one shared temperature scale, with the NWS narrative (TASK-0019). */
export function Outlook() {
  const { data, loading } = useReadModel("daily.json");
  const { units } = useUnits();
  const [open, setOpen] = useState<number | null>(null);
  const rows = useRef<(HTMLButtonElement | null)[]>([]);
  // A "Good day for…" window that opened the sheet gets focus back (TASK-0085).
  const opener = useRef<HTMLElement | null>(null);
  // Otherwise closing returns focus to the row of the day last shown, wherever navigation went.
  const onClose = useCallback((i: number) => {
    setOpen(null);
    (opener.current ?? rows.current[i])?.focus();
    opener.current = null;
  }, []);
  const openFrom = useCallback((i: number, from: HTMLElement) => {
    opener.current = from;
    setOpen(i);
  }, []);
  const days = data?.days ?? [];
  const scale = weekScale(days, units);
  if (!data || days.length === 0 || !scale) {
    return (
      <section className="card outlook" aria-labelledby="outlook-heading" aria-busy={loading}>
        <h3 id="outlook-heading">7-day outlook</h3>
        {!loading && <p>The daily forecast is unavailable right now.</p>}
      </section>
    );
  }
  const deg = (c: number | null) =>
    c === null ? "—" : `${Math.round(temperatureValue(c, units))}°`;
  return (
    <section className="card outlook" aria-labelledby="outlook-heading">
      <h3 id="outlook-heading">7-day outlook</h3>
      <p className="visually-hidden">
        Bars share one scale from {scale.min}° to {scale.max}°.
      </p>
      <ul className="outlook-days" data-scale={`${scale.min}-${scale.max}`}>
        {days.map((d, i) => {
          const part = d.day_period ?? d.night_period;
          const bar = rangeBar(d.temperature_min_c, d.temperature_max_c, scale, units);
          const pop = d.day_period?.pop ?? d.precip_probability_max_pct;
          return (
            <li key={d.day}>
              <button
                type="button"
                className="outlook-row"
                ref={(el) => {
                  rows.current[i] = el;
                }}
                aria-haspopup="dialog"
                aria-label={`${dayName(d.day, i)}: ${part?.short ?? "no narrative"}, low ${deg(d.temperature_min_c)}, high ${deg(d.temperature_max_c)}${pop !== null && pop >= 10 ? `, ${Math.round(pop)}% rain` : ""}. Open details`}
                onClick={() => setOpen(i)}
              >
                <span className="outlook-name">{dayName(d.day, i)}</span>
                {part ? (
                  <WeatherIcon name={part.icon} night={!d.day_period} label={part.short} />
                ) : (
                  <span className="weather-icon" />
                )}
                <span className="outlook-pop">
                  {pop !== null && pop >= 10 ? `${Math.round(pop)}%` : ""}
                </span>
                <span className="outlook-low">{deg(d.temperature_min_c)}</span>
                <span className="outlook-track" aria-hidden="true">
                  {bar && (
                    <span
                      className="outlook-bar"
                      data-left={bar.left.toFixed(3)}
                      data-width={bar.width.toFixed(3)}
                      style={{ left: `${bar.left * 100}%`, width: `${bar.width * 100}%` }}
                    />
                  )}
                </span>
                <span className="outlook-high">{deg(d.temperature_max_c)}</span>
              </button>
            </li>
          );
        })}
      </ul>
      <GoodDay days={days} onOpen={openFrom} />
      <DaySheet days={days} index={open} onIndex={setOpen} onClose={onClose} />
      <p className="outlook-afd">
        <a href={AFD_URL} target="_blank" rel="noopener noreferrer">
          Seattle forecast discussion (NWS)
        </a>
      </p>
    </section>
  );
}
