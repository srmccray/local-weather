/** How old the hero's observation is, and how that should look (TASK-0017). */

export type Freshness = "fresh" | "aging" | "stale";

export const AGING_MINUTES = 90;
export const STALE_MINUTES = 180;

export function ageMinutes(observedAt: string, now: Date): number {
  return Math.max(0, Math.floor((now.getTime() - Date.parse(observedAt)) / 60_000));
}

export function freshness(minutes: number): Freshness {
  if (minutes >= STALE_MINUTES) return "stale";
  return minutes >= AGING_MINUTES ? "aging" : "fresh";
}

export function ageText(minutes: number): string {
  if (minutes < 1) return "just now";
  if (minutes < 60) return `${minutes} min ago`;
  const hours = Math.floor(minutes / 60);
  const rest = minutes % 60;
  return rest === 0 || hours >= 6 ? `${hours} h ago` : `${hours} h ${rest} min ago`;
}
