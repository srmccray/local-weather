import type { components } from "../api/dist/schema.generated";
import { apiFetch, navigation } from "../api/session";

export type Station = components["schemas"]["StationOut"];
export type SeriesDoc = components["schemas"]["SeriesOut"];
export type CoverageDoc = components["schemas"]["CoverageOut"];
export type WindRoseDoc = components["schemas"]["WindRoseOut"];
export type RecordDoc = components["schemas"]["RecordOut"];

/** Owner API reads through the session wrapper, so an expired access token is refreshed. */
function get<T>(path: string, params: URLSearchParams | null, signal?: AbortSignal) {
  return apiFetch<T>(params ? `${path}?${params.toString()}` : path, { signal });
}

/** Refreshes the session if it needs it, then downloads the export (a plain link would save
 * a 401 body once the access token has expired). */
export async function downloadExport(href: string): Promise<void> {
  try {
    await apiFetch("/api/v1/auth/me");
  } catch {
    // The download then fails visibly; a lost session is already sent to sign-in.
  }
  navigation.assign(href);
}

export function fetchStations(signal?: AbortSignal): Promise<Station[]> {
  return get<Station[]>("/api/v1/stations", null, signal);
}

export function fetchSeries(
  q: { variable: string; stations: string[]; from: Date; to: Date; buckets: number },
  signal?: AbortSignal,
): Promise<SeriesDoc> {
  const params = new URLSearchParams({
    variable: q.variable,
    from: q.from.toISOString(),
    to: q.to.toISOString(),
    buckets: String(q.buckets),
  });
  for (const s of q.stations) params.append("station", s);
  return get<SeriesDoc>("/api/v1/series", params, signal);
}

export function fetchCoverage(from: Date, to: Date, signal?: AbortSignal): Promise<CoverageDoc> {
  return get<CoverageDoc>(
    "/api/v1/coverage",
    new URLSearchParams({ from: from.toISOString(), to: to.toISOString() }),
    signal,
  );
}

export function fetchWindRose(
  station: string,
  from: Date,
  to: Date,
  signal?: AbortSignal,
): Promise<WindRoseDoc> {
  return get<WindRoseDoc>(
    "/api/v1/wind-rose",
    new URLSearchParams({ station, from: from.toISOString(), to: to.toISOString() }),
    signal,
  );
}

export function fetchRecord(station: string, at: Date, signal?: AbortSignal): Promise<RecordDoc> {
  return get<RecordDoc>(
    "/api/v1/records",
    new URLSearchParams({ station, at: at.toISOString() }),
    signal,
  );
}

/** The CSV export link for one view: the raw rows, not buckets (TASK-0079). */
export function exportHref(q: { variable: string; stations: string[]; from: Date; to: Date }) {
  const params = new URLSearchParams({
    variable: q.variable,
    from: q.from.toISOString(),
    to: q.to.toISOString(),
  });
  for (const s of q.stations) params.append("station", s);
  return `/api/v1/export.csv?${params.toString()}`;
}
