/** Time ticks for the explorer's axes (TASK-0077): a step that fits ``max`` ticks. */
const H = 3_600_000;
const D = 24 * H;

type Step = { ms: number; months?: number; label: (d: Date) => string };

const hm = new Intl.DateTimeFormat("en-US", { hour: "numeric", timeZone: "America/Los_Angeles" });
const md = new Intl.DateTimeFormat("en-US", {
  month: "short",
  day: "numeric",
  timeZone: "America/Los_Angeles",
});
const my = new Intl.DateTimeFormat("en-US", { month: "short", year: "numeric", timeZone: "UTC" });
const yr = new Intl.DateTimeFormat("en-US", { year: "numeric", timeZone: "UTC" });

export const STEPS: Step[] = [
  { ms: H, label: (d) => hm.format(d) },
  { ms: 3 * H, label: (d) => hm.format(d) },
  { ms: 6 * H, label: (d) => hm.format(d) },
  { ms: 12 * H, label: (d) => hm.format(d) },
  { ms: D, label: (d) => md.format(d) },
  { ms: 2 * D, label: (d) => md.format(d) },
  { ms: 7 * D, label: (d) => md.format(d) },
  { ms: 30 * D, months: 1, label: (d) => my.format(d) },
  { ms: 91 * D, months: 3, label: (d) => my.format(d) },
  { ms: 365 * D, months: 12, label: (d) => yr.format(d) },
  { ms: 5 * 365 * D, months: 60, label: (d) => yr.format(d) },
  { ms: 10 * 365 * D, months: 120, label: (d) => yr.format(d) },
  { ms: 25 * 365 * D, months: 300, label: (d) => yr.format(d) },
];

export type Tick = { t: Date; label: string };

/** The smallest step giving at most ``max`` ticks; the last step otherwise. */
export function pickStep(spanMs: number, max: number): Step {
  return STEPS.find((s) => spanMs / s.ms <= max) ?? STEPS[STEPS.length - 1];
}

/** Ticks inside ``[from, to]``: whole hours/days (UTC) or month starts, by the chosen step. */
export function timeTicks(from: Date, to: Date, max = 6): Tick[] {
  const step = pickStep(to.getTime() - from.getTime(), max);
  const out: Tick[] = [];
  if (step.months) {
    const d = new Date(Date.UTC(from.getUTCFullYear(), from.getUTCMonth(), 1));
    const months = step.months;
    // Align to the step: whole years for yearly steps, quarters for 3 months.
    const total = d.getUTCFullYear() * 12 + d.getUTCMonth();
    const aligned = Math.ceil(total / months) * months;
    let m = aligned;
    for (;;) {
      const t = new Date(Date.UTC(Math.floor(m / 12), m % 12, 1));
      if (t > to) break;
      if (t >= from) out.push({ t, label: step.label(t) });
      m += months;
    }
    return out;
  }
  let t = Math.ceil(from.getTime() / step.ms) * step.ms;
  for (; t <= to.getTime(); t += step.ms)
    out.push({ t: new Date(t), label: step.label(new Date(t)) });
  return out;
}
