import type { components } from "../api/dist/schema.generated";

export type Station = components["schemas"]["StationOut"];
export type SeriesDoc = components["schemas"]["SeriesOut"];
export type CoverageDoc = components["schemas"]["CoverageOut"];
export type WindRoseDoc = components["schemas"]["WindRoseOut"];
export type RecordDoc = components["schemas"]["RecordOut"];

async function get<T>(path: string, params: URLSearchParams | null, signal?: AbortSignal) {
  const url = params ? `${path}?${params.toString()}` : path;
  const response = await fetch(url, {
    signal,
    credentials: "same-origin",
    headers: { Accept: "application/json" },
  });
  if (!response.ok) throw new Error(`${path} ${response.status}`);
  return (await response.json()) as T;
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
