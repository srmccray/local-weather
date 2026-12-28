import type { SeriesDoc } from "./api";

/** One drawable sample: a bucket (min/mean/max) or a raw point (all three equal). */
export type Sample = { t: number; lo: number; mean: number; hi: number; n: number };
export type Line = { station: string; samples: Sample[] };

/** The API's points-or-buckets per station as one shape, in time order. */
export function lines(doc: SeriesDoc): Line[] {
  return doc.series.map((s) => ({
    station: s.station,
    samples: s.points
      ? s.points.map((p) => ({ t: Date.parse(p.t), lo: p.v, mean: p.v, hi: p.v, n: 1 }))
      : (s.buckets ?? []).map((b) => ({
          t: Date.parse(b.t),
          lo: b.min,
          mean: b.mean,
          hi: b.max,
          n: b.n,
        })),
  }));
}

/** The sample nearest ``t`` in a time-ordered list, or ``null`` when empty. */
export function nearest(samples: Sample[], t: number): Sample | null {
  if (samples.length === 0) return null;
  let lo = 0;
  let hi = samples.length - 1;
  while (hi - lo > 1) {
    const mid = (lo + hi) >> 1;
    if (samples[mid].t <= t) lo = mid;
    else hi = mid;
  }
  return Math.abs(samples[lo].t - t) <= Math.abs(samples[hi].t - t) ? samples[lo] : samples[hi];
}

/** Every sample time across lines, sorted and unique: the table's rows. */
export function times(ls: Line[]): number[] {
  return [...new Set(ls.flatMap((l) => l.samples.map((s) => s.t)))].sort((a, b) => a - b);
}
