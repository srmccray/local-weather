/**
 * Chart labels drawn as HTML over an SVG (TASK-0095), so they stay a fixed CSS size however
 * far the chart's viewBox is scaled. Pure: the placement and thinning maths.
 */

export type Anchor = "start" | "middle" | "end";
export type Align = "baseline" | "middle" | "top";

export type Label = {
  key: string;
  /** Position in the chart's viewBox units. */
  x: number;
  y: number;
  text: string;
  className: string;
  anchor?: Anchor;
  align?: Align;
  /** Kept first when labels collide (a king tide). */
  priority?: boolean;
  /** Kept last when labels collide (an axis value). */
  minor?: boolean;
};

/** The label size in CSS px; `.chart-label` uses the same. */
export const LABEL_PX = 12;
/** A rough advance per character at LABEL_PX, for collision estimates. */
const CHAR_PX = LABEL_PX * 0.6;
const GAP_PX = 4;

/** The label's estimated width in CSS px. */
export const labelWidth = (text: string) => text.length * CHAR_PX;

/** The label's vertical extent in CSS px when the chart is `heightPx` tall. */
export function extentY(l: Label, viewH: number, heightPx: number): [number, number] {
  const at = (l.y / viewH) * heightPx;
  const align = l.align ?? "baseline";
  const top = align === "top" ? at : align === "middle" ? at - LABEL_PX / 2 : at - LABEL_PX;
  return [top, top + LABEL_PX];
}

/** The label's horizontal extent in CSS px when the chart is `widthPx` wide. */
export function extent(l: Label, viewW: number, widthPx: number): [number, number] {
  const at = (l.x / viewW) * widthPx;
  const w = labelWidth(l.text);
  const anchor = l.anchor ?? "middle";
  const left = anchor === "start" ? at : anchor === "end" ? at - w : at - w / 2;
  return [left, left + w];
}

/** Turn a label that would run off either edge into a start- or end-anchored one. */
export function fit(l: Label, viewW: number, widthPx: number): Label {
  if (widthPx <= 0) return l;
  const [left, right] = extent(l, viewW, widthPx);
  if (left < 0) return { ...l, x: 0, anchor: "start" };
  if (right > widthPx) return { ...l, x: viewW, anchor: "end" };
  return l;
}

export type Box = { viewW: number; viewH: number; widthPx: number; heightPx: number };

const rank = (l: Label) => (l.priority ? 0 : l.minor ? 2 : 1);

/**
 * The labels that fit at the chart's drawn size: priority labels first and axis values last,
 * left to right within each, each kept only if it clears every kept label by GAP_PX.
 */
export function thinLabels(labels: Label[], box: Box): Label[] {
  const { viewW, viewH, widthPx, heightPx } = box;
  if (widthPx <= 0 || heightPx <= 0) return labels;
  const placed = labels.map((l) => fit(l, viewW, widthPx));
  const order = placed
    .map((l, i) => ({ l, i }))
    .sort((a, b) => rank(a.l) - rank(b.l) || a.l.x - b.l.x);
  const kept: { i: number; l: Label; x: [number, number]; y: [number, number] }[] = [];
  for (const { l, i } of order) {
    const x = extent(l, viewW, widthPx);
    const y = extentY(l, viewH, heightPx);
    const clash = kept.some(
      (k) => x[0] < k.x[1] + GAP_PX && k.x[0] < x[1] + GAP_PX && y[0] < k.y[1] && k.y[0] < y[1],
    );
    if (!clash) kept.push({ i, l, x, y });
  }
  return kept.sort((a, b) => a.i - b.i).map((k) => k.l);
}
