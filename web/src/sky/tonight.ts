import { clockTime } from "../lib/time";

/** `almanac.json` `tonight` (TASK-0124, ADR-0036); each part is null when quiet. */
export type AuroraWatch = { kp_max: number; from: string; to: string; high: boolean };
export type MoonNote = { kind: "sets" | "rises" | "down" | "thin"; at: string | null };
export type StargazingWindow = { start: string; end: string; moon_note: MoonNote };
export type Tonight = { aurora: AuroraWatch | null; stargazing: StargazingWindow | null };

/** SWPC writes Kp in thirds: 5.67 is "6−", 6 is "6" and 6.33 is "6+". */
export function kpLabel(kp: number): string {
  const thirds = Math.round(kp * 3);
  const whole = Math.round(thirds / 3);
  const rest = thirds - whole * 3;
  return `${whole}${rest < 0 ? "−" : rest > 0 ? "+" : ""}`;
}

export function auroraLine(watch: AuroraWatch): string {
  const high = watch.high ? " It may be high in the sky." : "";
  return (
    `Aurora possible tonight: Kp ${kpLabel(watch.kp_max)} forecast from ` +
    `${clockTime(watch.from)}. Look north.${high}`
  );
}

function moonText(note: MoonNote): string {
  if (note.kind === "sets" && note.at) return `moon sets ${clockTime(note.at)}`;
  if (note.kind === "rises" && note.at) return `moon rises ${clockTime(note.at)}`;
  if (note.kind === "thin") return "thin moon";
  return "no moon";
}

export function stargazingLine(window: StargazingWindow): string {
  const span = `${clockTime(window.start)}–${clockTime(window.end)}`;
  return `Clear and dark ${span}; ${moonText(window.moon_note)}.`;
}

/** At most two lines, aurora first; none on a quiet night or with an older file. */
export function tonightLines(tonight: Tonight | undefined): { key: string; text: string }[] {
  if (!tonight) return [];
  return [
    ...(tonight.aurora ? [{ key: "aurora", text: auroraLine(tonight.aurora) }] : []),
    ...(tonight.stargazing ? [{ key: "stars", text: stargazingLine(tonight.stargazing) }] : []),
  ];
}
