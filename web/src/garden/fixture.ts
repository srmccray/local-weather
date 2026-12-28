import type { Garden } from "../api/readModels";

/** A garden.json body: 1,234 GDD (120 ahead), 412 chill hours, soil 6 °C. */
export function gardenFixture(over: Partial<Garden> = {}): Garden {
  return {
    gdd: {
      base_f: 50,
      cap_f: 86,
      since: "2026-01-01",
      total_f: 1234.4,
      normal_f: 1114.6,
      days: 358,
      missing: 0,
    },
    chill: {
      threshold_f: 45,
      since: "2026-11-01",
      hours: 412,
      estimated: 18,
      through: "2026-12-25T05:00:00+00:00",
    },
    soil: {
      depth_cm: 6,
      now_c: 6.1,
      days: [
        { date: "2026-12-24", mean_c: null },
        { date: "2026-12-25", mean_c: 5.8 },
        { date: "2026-12-26", mean_c: 5.2 },
        { date: "2026-12-27", mean_c: 4.9 },
      ],
    },
    ...over,
  };
}
