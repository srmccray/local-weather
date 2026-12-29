import { almanacJson, everything } from "./models";

/** `everything()` with `almanac.json` `tonight` set (TASK-0125); times are from now. */
export function withTonight(active: boolean) {
  const now = Date.now();
  const at = (hours: number) => new Date(now + hours * 3_600_000).toISOString();
  const tonight = active
    ? {
        aurora: { kp_max: 6.33, from: at(2), to: at(5), high: false },
        stargazing: {
          start: at(3),
          end: at(7),
          moon_note: { kind: "sets", at: at(2.5) },
        },
      }
    : { aurora: null, stargazing: null };
  return {
    ...everything(-120),
    "almanac.json": { ...almanacJson(-120), tonight },
  };
}
