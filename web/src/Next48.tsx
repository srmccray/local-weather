import { useEffect, useMemo, useState } from "react";
import { useTheme } from "./ThemeContext";
import { useUnits } from "./UnitsContext";
import { nextRain, upcomingHours } from "./lib/chart";
import { readout } from "./meteogram/layout";
import { Meteogram } from "./meteogram/Meteogram";
import { MeteogramTable } from "./meteogram/MeteogramTable";
import { useScrub } from "./meteogram/useScrub";
import { useForecastSource, useHourly } from "./forecast/ForecastSourceContext";
import { sourceLines } from "./forecast/selection";

/** The next 48 hours from `hourly.json` as a scrubbable meteogram (TASK-0018, TASK-0066). */
export function Next48() {
  const { data, loading } = useHourly();
  const { almanac } = useTheme();
  const { units } = useUnits();
  const { choice } = useForecastSource();

  // "Now" is when the document arrived, so the window moves with each refresh.
  const [now, setNow] = useState(() => new Date());
  useEffect(() => setNow(new Date()), [data]);
  const hours = useMemo(() => (data ? upcomingHours(data.hours, now) : []), [data, now]);
  const n = hours.length;
  const scrub = useScrub(n, (i) => readout(hours[i], units));
  const sources = sourceLines(data?.selection, choice, units);

  if (!data || n === 0) {
    return (
      <section className="card next48" aria-labelledby="next48-heading" aria-busy={loading}>
        <h3 id="next48-heading">Next 48 hours</h3>
        {!loading && <p>The hourly forecast is unavailable right now.</p>}
      </section>
    );
  }

  const text = readout(hours[scrub.index], units);
  return (
    <section className="card next48" aria-labelledby="next48-heading">
      <h3 id="next48-heading">Next 48 hours</h3>
      <p className="next48-caption">{nextRain(hours, now)}</p>
      {sources.map((line) => (
        <p className="next48-source" key={line}>
          {line}
        </p>
      ))}
      <Meteogram
        hours={hours}
        days={almanac.data?.days ?? []}
        units={units}
        now={now}
        index={scrub.index}
        valueText={text}
        onKeyDown={scrub.onKeyDown}
        onPointer={scrub.onPointer}
      />
      <p className="next48-readout">{text}</p>
      <p className="visually-hidden" aria-live="polite" data-testid="next48-announce">
        {scrub.announced}
      </p>
      <p className="meteogram-key">
        <span className="key-temp">Temperature</span>
        <span className="key-feels">Feels like</span>
        <span className="key-rain">Rain (bar: amount, line: chance)</span>
      </p>
      <MeteogramTable hours={hours} units={units} />
    </section>
  );
}
