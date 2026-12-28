/** The saved backdrop (TASK-0091, ADR-0031 §2). Pure apart from the storage passed in. */
export const BACKDROP_KEY = "lw_backdrop";

export const BACKDROPS = [
  { key: "live-sky", label: "Live sky" },
  { key: "seasons", label: "Seasons" },
  { key: "tideline", label: "Tideline" },
  { key: "minimal", label: "Minimal" },
] as const;

export type Backdrop = (typeof BACKDROPS)[number]["key"];

const valid = (v: string | null): v is Backdrop => BACKDROPS.some((b) => b.key === v);

/** The saved choice, else Minimal: on first visit, and under reduced data. */
export function readBackdrop(storage: Pick<Storage, "getItem"> | null): Backdrop {
  let saved: string | null = null;
  try {
    saved = storage?.getItem(BACKDROP_KEY) ?? null;
  } catch {
    saved = null; // storage can throw in private modes
  }
  return valid(saved) ? saved : "minimal";
}

export function saveBackdrop(storage: Pick<Storage, "setItem"> | null, choice: Backdrop): void {
  try {
    storage?.setItem(BACKDROP_KEY, choice);
  } catch {
    // Not saved; the choice still applies until reload.
  }
}
