import type { CSSProperties } from "react";
import { useEffect, useState } from "react";
import { heroConditions } from "../Hero";
import { backdropSky } from "../lib/backdropPalette";
import { localDate } from "../lib/chart";
import { seasonSky } from "../lib/seasons";
import { cssStop, mixLch, skyStops, type Lch } from "../lib/sky";
import { usePageVisible } from "../lib/motion";
import { useAlmanacDays } from "../ThemeContext";
import { useReadModel } from "../useReadModel";
import { useBackdrop } from "./BackdropContext";
import { TidelineWaves } from "./TidelineWaves";

/**
 * The page backdrop (TASK-0091, ADR-0031): one fixed, decorative layer behind the cards.
 * Live sky paints a full-height gradient from the hero's sky, floored so it stays visible
 * (TASK-0101, ADR-0032), Seasons leans it toward the week of the year (TASK-0092), and
 * Minimal renders nothing.
 */
export function AmbientBackdrop() {
  const { backdrop } = useBackdrop();
  if (backdrop === "minimal") return null;
  if (backdrop === "tideline") return <TidelineWaves />;
  return <Auras theme={backdrop} />;
}

/** Live sky colours the gradient and auras from the hero's sky; Seasons leans them seasonal. */
function Auras({ theme }: { theme: "live-sky" | "seasons" }) {
  const now = useMinute();
  const days = useAlmanacDays();
  const current = useReadModel("now.json").data;
  const first = useReadModel("hourly.json").data?.hours?.[0] ?? null;
  const visible = usePageVisible();
  const primary = current?.primary ? current.stations[current.primary] : undefined;
  const live = skyStops(now, days, heroConditions(primary?.description ?? null, first));
  const sky = backdropSky(
    theme === "seasons" ? seasonSky(localDate(new Date(now).toISOString()), live) : live,
  );
  // The third aura sits between the sky's top and bottom colours.
  const half = (s: { top: Lch; bottom: Lch }) => mixLch(s.top, s.bottom, 0.5);
  const middle = {
    ...sky,
    light: { top: half(sky.light), bottom: half(sky.light) },
    dark: { top: half(sky.dark), bottom: half(sky.dark) },
  };
  const style = {
    "--aura-1": cssStop(sky, "top"),
    "--aura-2": cssStop(sky, "bottom"),
    "--aura-3": cssStop(middle, "bottom"),
  } as CSSProperties;
  return (
    <div
      className="ambient-backdrop"
      data-backdrop={theme}
      data-sky={sky.phase}
      data-paused={String(!visible)}
      aria-hidden="true"
      style={style}
    >
      <span className="aura aura-1" />
      <span className="aura aura-2" />
      <span className="aura aura-3" />
    </div>
  );
}

/** The time, refreshed each minute: the sky moves slowly. */
function useMinute(): number {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const timer = window.setInterval(() => setNow(Date.now()), 60_000);
    return () => window.clearInterval(timer);
  }, []);
  return now;
}
