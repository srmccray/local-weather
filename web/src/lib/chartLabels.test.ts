import { describe, expect, it } from "vitest";
import { LABEL_PX, extent, extentY, fit, labelWidth, thinLabels, type Label } from "./chartLabels";

const at = (x: number, text = "4:27 AM", extra: Partial<Label> = {}): Label => ({
  key: `${x}-${text}`,
  x,
  y: 50,
  text,
  className: "tide-label",
  ...extra,
});

describe("US-0095 chart labels", () => {
  it("measures by anchor in CSS px", () => {
    const w = labelWidth("4:27 AM");
    expect(extent(at(360), 720, 360)).toEqual([180 - w / 2, 180 + w / 2]);
    expect(extent(at(360, "4:27 AM", { anchor: "start" }), 720, 360)).toEqual([180, 180 + w]);
    expect(extent(at(360, "4:27 AM", { anchor: "end" }), 720, 360)).toEqual([180 - w, 180]);
  });

  it("pulls labels at the edges inside the chart", () => {
    expect(fit(at(2), 720, 330)).toMatchObject({ x: 0, anchor: "start" });
    expect(fit(at(718), 720, 330)).toMatchObject({ x: 720, anchor: "end" });
    expect(fit(at(360), 720, 330)).toEqual(at(360));
    // Unmeasured (width 0) leaves labels alone.
    expect(fit(at(2), 720, 0)).toEqual(at(2));
  });

  const box = (widthPx: number) => ({
    viewW: 720,
    viewH: 200,
    widthPx,
    heightPx: (widthPx * 200) / 720,
  });

  it("keeps every label when they fit, and thins when they collide", () => {
    const xs = [60, 180, 300, 420, 540, 660].map((x) => at(x));
    expect(thinLabels(xs, box(1200))).toHaveLength(6);
    const thin = thinLabels(xs, box(200));
    expect(thin.length).toBeLessThan(6);
    expect(thin.length).toBeGreaterThan(0);
    // What is kept never overlaps.
    const boxes = thin.map((l) => extent(l, 720, 200)).sort((a, b) => a[0] - b[0]);
    for (let i = 1; i < boxes.length; i++)
      expect(boxes[i][0]).toBeGreaterThanOrEqual(boxes[i - 1][1]);
  });

  it("keeps a king tide over its neighbours, and data over an axis value", () => {
    const king = at(370, "King tide 12:51 PM", { priority: true });
    expect(thinLabels([at(330), king, at(410)], box(330)).map((l) => l.text)).toEqual([
      "King tide 12:51 PM",
    ]);
    const axis = at(0, "-2", { minor: true, anchor: "start" });
    expect(thinLabels([axis, at(4, "5:39 AM")], box(330)).map((l) => l.text)).toEqual(["5:39 AM"]);
  });

  it("only clashes when the labels also overlap vertically", () => {
    const high = at(360, "4:27 AM", { y: 20 });
    const low = at(360, "10:27 AM", { y: 180, align: "top" });
    expect(thinLabels([high, low], box(330))).toHaveLength(2);
    expect(extentY(low, 200, 100)).toEqual([90, 90 + LABEL_PX]);
    expect(extentY(high, 200, 100)).toEqual([10 - LABEL_PX, 10]);
    expect(extentY({ ...high, align: "middle" }, 200, 100)).toEqual([
      10 - LABEL_PX / 2,
      10 + LABEL_PX / 2,
    ]);
  });

  it("leaves labels alone before the chart is measured", () => {
    expect(
      thinLabels([at(2), at(3)], { viewW: 720, viewH: 200, widthPx: 0, heightPx: 0 }),
    ).toHaveLength(2);
  });

  it("returns labels in their original order", () => {
    const king = at(600, "King tide 1:00 PM", { priority: true });
    const kept = thinLabels([at(100), king], box(1200));
    expect(kept.map((l) => l.x)).toEqual([100, 600]);
  });
});
