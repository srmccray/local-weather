import { useReadModel } from "../useReadModel";
import { samples, toExtremes } from "./tideCurve";
import { TIDELINE_HEIGHT, TIDELINE_WIDTH, tidelinePath } from "./tidelinePath";

const HOUR = 3_600_000;

/** Decorative: the next 24 h of tide under the header. The data itself is in the Tides card. */
export function Tideline() {
  const { data } = useReadModel("tides.json");
  const now = Date.now();
  const d = tidelinePath(samples(toExtremes(data?.extremes ?? []), now, now + 24 * HOUR, HOUR / 4));
  if (!d) return null;
  return (
    <svg
      className="tideline"
      viewBox={`0 0 ${TIDELINE_WIDTH} ${TIDELINE_HEIGHT}`}
      preserveAspectRatio="none"
      aria-hidden="true"
      focusable="false"
    >
      <path d={d} />
    </svg>
  );
}
