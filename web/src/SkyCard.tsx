import { MoonPhase } from "./sky/MoonPhase";
import { SunArc } from "./sky/SunArc";
import { TonightLines } from "./sky/TonightLines";
import { useTheme } from "./ThemeContext";
import { change, clockTime, duration, shortDate } from "./lib/time";

const HALF_CYCLE_DAYS = 29.530588853 / 2;
const PHASE_LABEL = {
  new: "New",
  first_quarter: "First quarter",
  full: "Full",
  last_quarter: "Last quarter",
} as const;

/** Sun and moon for today from `almanac.json` (TASK-0022). */
export function SkyCard() {
  const { data, loading } = useTheme().almanac;
  const today = data?.days[0];
  if (!today) {
    return (
      <section className="card" aria-labelledby="sky-heading" aria-busy={loading}>
        <h3 id="sky-heading">Sun and moon</h3>
        {!loading && <p>The almanac is unavailable right now.</p>}
      </section>
    );
  }
  const { sun, moon } = today;
  const span = (s: { start: string; end: string } | null) =>
    s ? `${clockTime(s.start)}–${clockTime(s.end)}` : "—";
  const upcoming = Object.entries(data.next_phases).sort(([, a], [, b]) => a.localeCompare(b));
  return (
    <section className="card sky-card" aria-labelledby="sky-heading">
      <h3 id="sky-heading">Sun and moon</h3>
      <TonightLines tonight={data.tonight} />
      <SunArc day={today} tomorrow={data.days[1]} now={Date.now()} />
      <dl className="sky-facts">
        <div>
          <dt>Sunrise</dt>
          <dd>{clockTime(sun.sunrise)}</dd>
        </div>
        <div>
          <dt>Sunset</dt>
          <dd>{clockTime(sun.sunset)}</dd>
        </div>
        <div>
          <dt>Daylight</dt>
          <dd>
            {duration(sun.day_length_s)}{" "}
            <span
              className="sky-change"
              aria-label={`${change(sun.day_length_change_s)} from yesterday`}
            >
              ({change(sun.day_length_change_s)})
            </span>
          </dd>
        </div>
        <div>
          <dt>Golden hour</dt>
          <dd>
            {span(sun.golden_morning)}, {span(sun.golden_evening)}
          </dd>
        </div>
      </dl>
      <div className="sky-moon">
        <MoonPhase
          illumination={moon.illumination}
          waxing={moon.age_days < HALF_CYCLE_DAYS}
          name={moon.name}
        />
        <div>
          <p aria-hidden="true">
            <strong>{moon.name}</strong>, {Math.round(moon.illumination * 100)}% lit
          </p>
          <MoonTimes rise={moon.moonrise} set={moon.moonset} />
        </div>
      </div>
      <ul className="sky-phases" aria-label="Next moon phases">
        {upcoming.map(([name, at]) => (
          <li key={name}>
            {PHASE_LABEL[name as keyof typeof PHASE_LABEL]} {shortDate(at)}
          </li>
        ))}
      </ul>
    </section>
  );
}

/** "Rises 6:51 PM, sets 8:26 AM", in the order they happen (TASK-0123). */
function MoonTimes({ rise, set }: { rise?: string | null; set?: string | null }) {
  const events = [
    rise ? { at: rise, text: `rises ${clockTime(rise)}` } : null,
    set ? { at: set, text: `sets ${clockTime(set)}` } : null,
  ]
    .filter((e): e is { at: string; text: string } => e !== null)
    .sort((a, b) => a.at.localeCompare(b.at));
  if (events.length === 0) return null;
  const text = events.map((e) => e.text).join(", ");
  return <p className="sky-moon-times">Moon {text}</p>;
}
