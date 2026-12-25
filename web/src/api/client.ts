import type { components } from "./dist/schema.generated";

export type Health = components["schemas"]["Health"];

export async function fetchHealth(signal?: AbortSignal): Promise<Health> {
  const response = await fetch("/healthz", { signal, headers: { Accept: "application/json" } });
  if (!response.ok) throw new Error(`healthz ${response.status}`);
  return (await response.json()) as Health;
}
