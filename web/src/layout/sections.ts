/** The dashboard's sections, in page order (TASK-0065). `heading` is the id focused on jump. */
export type Section = { id: string; label: string; heading: string };

export const SECTIONS: Section[] = [
  { id: "now", label: "Now", heading: "now-heading" },
  { id: "coast", label: "Coast", heading: "coast-heading" },
  { id: "sky", label: "Sky", heading: "sky-section-heading" },
  { id: "climate", label: "Climate", heading: "climate-section-heading" },
];

/** How far below the sticky line a section's top may sit and still count (its scroll margin). */
export const SPY_SLACK_PX = 24;

/**
 * The current section: the last one whose top has reached the line under the sticky bars.
 * `tops` are viewport-relative tops in page order; before the first, the first is current.
 * At the bottom of the page the last section is current.
 */
export function currentSection(tops: number[], line: number, atBottom = false): number {
  // A short last section can never reach the line: at the page's end, it is current.
  if (atBottom && tops.length) return tops.length - 1;
  let current = 0;
  tops.forEach((top, i) => {
    if (top <= line + SPY_SLACK_PX) current = i;
  });
  return current;
}
