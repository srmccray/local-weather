// Offline decisions for the gate and the notice (TASK-0020). Pure.

export const OWNER_KEY = "lw-owner";

/** The owner this browser last verified, from localStorage; anything malformed is none. */
export function rememberedOwner(raw: string | null): { sub: string } | null {
  if (!raw) return null;
  try {
    const value: unknown = JSON.parse(raw);
    if (
      typeof value === "object" &&
      value !== null &&
      typeof (value as { sub?: unknown }).sub === "string" &&
      (value as { sub: string }).sub.length > 0
    ) {
      return { sub: (value as { sub: string }).sub };
    }
  } catch {
    /* not JSON */
  }
  return null;
}

/**
 * What the gate does when the session check throws. A network error (a TypeError from
 * fetch, or the browser reporting itself offline) with a remembered owner opens the cached
 * dashboard. Anything else, such as a 5xx, is "unavailable".
 */
export function gateOnFailure(
  error: unknown,
  online: boolean,
  remembered: { sub: string } | null,
): "offline" | "unavailable" {
  const network = error instanceof TypeError || !online;
  return network && remembered ? "offline" : "unavailable";
}

/** "Offline · showing data from 07:40", with the date when the snapshot is not from today. */
export function offlineNotice(
  generatedAt: string | null | undefined,
  now: Date,
  zone?: string,
): string {
  if (!generatedAt) return "Offline · showing saved data";
  const at = new Date(generatedAt);
  if (Number.isNaN(at.getTime())) return "Offline · showing saved data";
  const day = (d: Date) => d.toLocaleDateString("en-CA", { timeZone: zone });
  const time = at.toLocaleTimeString("en-GB", {
    hour: "2-digit",
    minute: "2-digit",
    timeZone: zone,
  });
  if (day(at) === day(now)) return `Offline · showing data from ${time}`;
  const date = at.toLocaleDateString("en-US", { month: "short", day: "numeric", timeZone: zone });
  return `Offline · showing data from ${date}, ${time}`;
}

/** Remove every lw-* cache and the remembered owner, so a signed-out browser keeps no weather. */
export async function forgetEverything(): Promise<void> {
  try {
    localStorage.removeItem(OWNER_KEY);
  } catch {
    /* storage disabled */
  }
  if (typeof caches === "undefined") return;
  const names = await caches.keys().catch(() => [] as string[]);
  await Promise.all(names.filter((n) => n.startsWith("lw-")).map((n) => caches.delete(n)));
}
