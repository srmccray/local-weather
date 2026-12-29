import { useEffect, useState, type CSSProperties } from "react";
import type { ForecastHour, ReadModels } from "./api/readModels";
import { FreshnessChip } from "./FreshnessChip";
import { useAlmanacDays } from "./ThemeContext";
import { WeatherIcon } from "./icons/WeatherIcon";
import { conditionFromText } from "./lib/conditions";
import { usePageVisible } from "./lib/motion";
import { cssStop, skyStops, type Conditions } from "./lib/sky";
import { phrase } from "./summary/phrase";
import { NowcastStrip } from "./nowcast/NowcastStrip";
import { usePublishSnapshot } from "./layout/HeroSnapshot";
import { useTween } from "./lib/useTween";
import { skyTheme } from "./lib/theme";
import { useUnits } from "./UnitsContext";
import { WindCompass } from "./WindCompass";
import { feelsLikeC } from "./lib/feelsLike";
import { percent, precipitation, pressure, temperature, temperatureDelta } from "./lib/units";
import { useReadModel } from "./useReadModel";
import { useHourly } from "./forecast/ForecastSourceContext";

const TREND = { rising: "↑", falling: "↓", steady: "→" } as const;

/** What the sky looks like now: the observation's words, then the first forecast hour. */
export function heroConditions(description: string | null, first: ForecastHour | null): Conditions {
  const icon = conditionFromText(description);
  const wetNow = (first?.precip_mm ?? 0) >= 0.25;
  const precip =
    icon === "snow" || icon === "sleet"
      ? "snow"
      : ["drizzle", "rain", "heavy-rain", "showers", "thunder"].includes(icon) || wetNow
        ? "rain"
        : null;
  return { cover: first?.sky_cover_pct ?? null, precip, fog: icon === "fog" };
}

/** Current conditions from `now.json` (TASK-0017). */
export function Hero() {
  const { data, error, loading } = useReadModel("now.json");
  const hourly = useHourly();
  // Fetched with now.json, so the strip is in place before the hero shows (no layout shift).
  const nowcast = useReadModel("nowcast.json");
  // The "vs normal" chip adds a line: wait for climate.json too, so the hero never grows after
  // its first paint and shifts the page (a layout shift on phones, CI only).
  const climate = useReadModel("climate.json");
  const visible = usePageVisible();
  const { units } = useUnits();
  const days = useAlmanacDays();
  const [now, setNow] = useState(() => new Date());
  useEffect(() => {
    const timer = window.setInterval(() => setNow(new Date()), 30_000);
    return () => window.clearInterval(timer);
  }, []);

  const shown = data?.primary ? data.stations[data.primary] : undefined;
  usePublishSnapshot(
    shown && shown.temperature_c !== null
      ? { temperature: temperature(shown.temperature_c, units), description: shown.description }
      : null,
  );

  const tweenedC = useTween(shown?.temperature_c ?? null);

  if (
    (loading && !data) ||
    (nowcast.loading && !nowcast.data) ||
    (climate.loading && !climate.data)
  ) {
    return (
      <section className="hero hero-skeleton" aria-labelledby="now-heading" aria-busy="true">
        <h2 id="now-heading">Now</h2>
        <div className="skeleton-block" />
      </section>
    );
  }
  const primary = data?.primary ? data.stations[data.primary] : undefined;
  if (!data || !primary) {
    return (
      <section className="hero" aria-labelledby="now-heading">
        <h2 id="now-heading">Now</h2>
        <p>{error ? "Current conditions are unavailable right now." : "No observations yet."}</p>
      </section>
    );
  }
  const name = data.station_names[primary.station] ?? primary.station;
  const conditions = heroConditions(primary.description, hourly.data?.hours?.[0] ?? null);
  const sky = skyStops(now.getTime(), days, conditions);
  const style = {
    "--hero-sky-top": cssStop(sky, "top"),
    "--hero-sky-bottom": cssStop(sky, "bottom"),
  } as CSSProperties;
  const feels = feelsLikeC(primary.temperature_c, primary.wind_speed_ms, primary.humidity_pct);
  const today = data.today;
  const trend = today.pressure_trend;
  return (
    <section
      className="hero hero-sky"
      aria-labelledby="now-heading"
      style={style}
      data-sky={sky.phase}
      data-precip={visible && conditions.precip ? conditions.precip : undefined}
    >
      <div className="hero-top">
        <h2 id="now-heading">Now</h2>
        <FreshnessChip
          observedAt={primary.observed_at}
          station={name}
          now={now}
          failed={error}
          generatedAt={data?.generated_at}
        />
      </div>
      <div className="hero-main">
        <p
          className="hero-temp"
          aria-label={`Temperature ${temperature(primary.temperature_c, units)}`}
        >
          {temperature(tweenedC ?? primary.temperature_c, units)}
        </p>
        <div className="hero-condition">
          <p className="hero-description">
            <WeatherIcon
              name={conditionFromText(primary.description)}
              night={skyTheme(now, days) === "night"}
            />
            <span>{primary.description ?? "—"}</span>
          </p>
          {feels !== null &&
            primary.temperature_c !== null &&
            Math.round(feels) !== Math.round(primary.temperature_c) && (
              <p>Feels like {temperature(feels, units)}</p>
            )}
        </div>
        <WindCompass
          dirDeg={primary.wind_dir_deg}
          speedMs={primary.wind_speed_ms}
          gustMs={primary.wind_gust_ms}
          units={units}
        />
      </div>
      {data.summary && data.summary.clauses.length > 0 && (
        <p className="hero-summary">{phrase(data.summary.clauses, units, now)}</p>
      )}
      <NowcastStrip data={nowcast.data} now={now} />
      <dl className="hero-facts">
        <div>
          <dt>Humidity</dt>
          <dd>{percent(primary.humidity_pct)}</dd>
        </div>
        <div>
          <dt>Dew point</dt>
          <dd>{temperature(primary.dewpoint_c, units)}</dd>
        </div>
        <div>
          <dt>Pressure</dt>
          <dd>
            {pressure(primary.sea_level_pressure_hpa ?? primary.pressure_hpa, units)}
            {trend && (
              <span className="pressure-trend" aria-label={`, ${trend}`}>
                {" "}
                {TREND[trend]}
              </span>
            )}
          </dd>
        </div>
        <div>
          <dt>Today</dt>
          <dd>
            <span className="hero-hilo">
              {temperature(today.high_c, units)} / {temperature(today.low_c, units)}
            </span>
            <NormalChips climate={climate.data} />
          </dd>
        </div>
        <div>
          <dt>Rain today</dt>
          <dd>{precipitation(today.precip_mm, units)}</dd>
        </div>
      </dl>
    </section>
  );
}

/** "+6°F vs normal" for today's high so far, from climate.json (TASK-0026). */
function NormalChips({ climate }: { climate: ReadModels["climate.json"] | null }) {
  const { units } = useUnits();
  const delta = climate?.departure_high_c;
  if (typeof delta !== "number") return null;
  return (
    <span className="normal-chip" data-sign={Math.sign(delta)}>
      <span className="visually-hidden">High </span>
      {temperatureDelta(delta, units)} vs normal
    </span>
  );
}
