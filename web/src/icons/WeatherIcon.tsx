import type { WeatherIconName } from "../api/readModels";

/** Our own weather glyphs (TASK-0019): NWS icon URLs are external and never loaded. */
const SUN = (
  <g className="icon-sun">
    <circle cx="12" cy="12" r="4.5" />
    <path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M4.9 19.1 7 17M17 7l2.1-2.1" />
  </g>
);
const MOON = <path className="icon-moon" d="M15.5 3.5a8.5 8.5 0 1 0 5 15 7 7 0 0 1-5-15z" />;
const CLOUD = (
  <path
    className="icon-cloud"
    d="M7 18h10.5a4 4 0 0 0 .4-8 6 6 0 0 0-11.6 1.6A3.3 3.3 0 0 0 7 18z"
  />
);
const SMALL_CLOUD = (
  <path
    className="icon-cloud"
    d="M9 20h9a3.4 3.4 0 0 0 .3-6.8 5 5 0 0 0-9.7 1.3A2.8 2.8 0 0 0 9 20z"
  />
);
const DROPS = <path className="icon-drop" d="M8 20l-1 2.5M12 20l-1 2.5M16 20l-1 2.5" />;
const DRIZZLE = <path className="icon-drop" d="M9 20.5l-.5 1.2M15 20.5l-.5 1.2" />;
const HEAVY = (
  <path className="icon-drop" d="M7 20l-1.5 3.5M10.5 20 9 23.5M14 20l-1.5 3.5M17.5 20 16 23.5" />
);
const FLAKES = <path className="icon-drop" d="M8 21.5h.01M12 22.5h.01M16 21.5h.01" />;

function glyph(name: WeatherIconName, night: boolean) {
  const sky = night ? MOON : SUN;
  switch (name) {
    case "clear":
      return sky;
    case "partly":
      return (
        <>
          <g transform="translate(-3 -3) scale(0.8)">{sky}</g>
          {SMALL_CLOUD}
        </>
      );
    case "cloudy":
      return CLOUD;
    case "drizzle":
      return (
        <g transform="translate(0 -2)">
          {CLOUD}
          {DRIZZLE}
        </g>
      );
    case "rain":
      return (
        <g transform="translate(0 -2)">
          {CLOUD}
          {DROPS}
        </g>
      );
    case "heavy-rain":
      return (
        <g transform="translate(0 -2)">
          {CLOUD}
          {HEAVY}
        </g>
      );
    case "sleet":
      return (
        <g transform="translate(0 -2)">
          {CLOUD}
          <path className="icon-drop" d="M8 20l-1 2.5M16 20l-1 2.5M12 21.5h.01" />
        </g>
      );
    case "showers":
      return (
        <>
          <g transform="translate(-3 -4) scale(0.7)">{sky}</g>
          <g transform="translate(0 -2)">
            {SMALL_CLOUD}
            {DROPS}
          </g>
        </>
      );
    case "snow":
      return (
        <g transform="translate(0 -2)">
          {CLOUD}
          {FLAKES}
        </g>
      );
    case "fog":
      return <path className="icon-cloud" d="M4 8h16M3 12h18M5 16h14M7 20h10" />;
    case "wind":
      return <path className="icon-cloud" d="M3 9h11a3 3 0 1 0-3-3M3 14h15a3 3 0 1 1-3 3M3 19h7" />;
    case "thunder":
      return (
        <g transform="translate(0 -2)">
          {CLOUD}
          <path className="icon-bolt" d="M12.5 17l-2.5 4h3l-2 4" />
        </g>
      );
  }
}

export function WeatherIcon({
  name,
  night = false,
  label,
}: {
  name: WeatherIconName;
  night?: boolean;
  label?: string;
}) {
  return (
    <svg
      viewBox="0 0 24 24"
      width="32"
      height="32"
      className="weather-icon"
      data-night={night ? "true" : undefined}
      data-icon={name}
      role={label ? "img" : undefined}
      aria-label={label}
      aria-hidden={label ? undefined : true}
    >
      {glyph(name, night)}
    </svg>
  );
}
