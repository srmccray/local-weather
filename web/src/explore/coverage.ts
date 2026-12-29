import type { CoverageDoc } from "./api";

/** Coverage cells for the grid (TASK-0077): one per provider per hour, or per day for long ranges. */
export type Status = "failed" | "missed" | "late" | "recovered" | "ok" | "none";

export const GLYPH: Record<Status, string> = {
  failed: "✕",
  missed: "·",
  late: "◐",
  recovered: "↻",
  ok: "",
  none: "",
};
export const WORDS: Record<Status, string> = {
  failed: "failed",
  missed: "missed",
  late: "late",
  recovered: "recovered",
  ok: "ran",
  none: "no run expected",
};
/** Ranges longer than this show one cell per day. */
export const HOURLY_MAX_H = 72;

const H = 3_600_000;
const D = 24 * H;
const RANK: Status[] = ["none", "ok", "recovered", "late", "missed", "failed"];

type Cell = CoverageDoc["providers"][number]["hours"][number];

export function status(cell: Cell | undefined): Status {
  if (!cell) return "none";
  const failed = cell.counts.failed ?? 0;
  const recovered = cell.counts.recovered ?? 0;
  // A failure with a success in the same hour (a retry or the :05 catch-up) recovered.
  if (failed > 0 && recovered + (cell.counts.succeeded ?? 0) === 0) return "failed";
  if (cell.missed) return "missed";
  if (cell.late > 0) return "late";
  if (failed > 0 || recovered > 0) return "recovered";
  return Object.values(cell.counts).some((n) => n > 0) ? "ok" : "none";
}

/** The worse of two statuses: failed > missed > late > recovered > ran > none. */
export function worst(a: Status, b: Status): Status {
  return RANK.indexOf(a) >= RANK.indexOf(b) ? a : b;
}

export type Grid = {
  /** Column start instants (ms). */
  columns: number[];
  stepMs: number;
  rows: { provider: string; cells: Status[] }[];
};

export function grid(doc: CoverageDoc): Grid {
  const from = Date.parse(doc.start);
  const to = Date.parse(doc.end);
  const stepMs = to - from > HOURLY_MAX_H * H ? D : H;
  const first = Math.floor(from / stepMs) * stepMs;
  const columns: number[] = [];
  for (let t = first; t < to; t += stepMs) columns.push(t);
  const rows = doc.providers.map((p) => {
    const cells: Status[] = columns.map(() => "none");
    for (const c of p.hours) {
      const i = Math.floor((Date.parse(c.t) - first) / stepMs);
      if (i >= 0 && i < cells.length) cells[i] = worst(cells[i], status(c));
    }
    return { provider: p.provider, cells };
  });
  return { columns, stepMs, rows };
}

/** Every hour that did not simply run, for the table equivalent. */
export function problems(doc: CoverageDoc): { provider: string; t: string; status: Status }[] {
  return doc.providers.flatMap((p) =>
    p.hours
      .map((c) => ({ provider: p.provider, t: c.t, status: status(c) }))
      .filter((r) => r.status !== "ok" && r.status !== "none"),
  );
}
