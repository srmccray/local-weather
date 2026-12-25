import { useUnits } from "../UnitsContext";
import { linePath, linearScale, niceDomain } from "../lib/chart";
import { height, heightValue, temperature } from "../lib/units";
import { useReadModel } from "../useReadModel";
import { hourAt, wavesText, windText } from "./marine";

const W = 240;
const H = 48;

/** Saratoga Passage and Admiralty Inlet: NWS zone text and model waves (TASK-0024). */
export function MarineCard() {
  const { data, loading } = useReadModel("marine.json");
  const { units } = useUnits();
  const zones = (data?.zones ?? []).filter((z) => z.periods.length > 0);
  if (!data || (zones.length === 0 && data.hours.length === 0)) {
    return (
      <section className="card" aria-labelledby="marine-heading" aria-busy={loading}>
        <h2 id="marine-heading">Marine</h2>
        {!loading && <p>The marine forecast is unavailable right now.</p>}
      </section>
    );
  }

  const hours = data.hours;
  const current = hourAt(hours, Date.now());
  const waves = hours.map((h) =>
    h.wave_height_m === null ? null : heightValue(h.wave_height_m, units),
  );
  const domain = niceDomain([0, ...waves], 0.5, 1);
  const y = linearScale(domain, [H - 4, 4]);
  const x = (i: number) => (hours.length > 1 ? (i * W) / (hours.length - 1) : 0);

  return (
    <section className="card marine-card" aria-labelledby="marine-heading">
      <h2 id="marine-heading">Marine</h2>
      {data.alerts.map((a) => (
        <p key={a.id} className="marine-alert" role="status">
          <strong>{a.event}</strong> {a.headline ?? a.area}
        </p>
      ))}
      <div className="marine-zones">
        {zones.map((z) => {
          const next = z.periods[0];
          return (
            <article key={z.zone} className="marine-zone" aria-label={z.name}>
              <h3>
                {z.name} <span className="marine-zone-id">{z.zone}</span>
              </h3>
              <dl className="marine-facts">
                <dt>{next.name}</dt>
                <dd>
                  <span className="marine-wind">{windText(next.wind)}</span>
                  {" · "}
                  <span className="marine-waves">Waves {wavesText(next.waves)}</span>
                </dd>
              </dl>
              <details>
                <summary>Full forecast</summary>
                {z.periods.map((p) => (
                  <p key={p.number}>
                    <strong>{p.name}:</strong> {p.text}
                  </p>
                ))}
              </details>
            </article>
          );
        })}
      </div>
      {current && (
        <div className="marine-model">
          <p>
            Waves now{" "}
            <strong className="marine-wave-now">{height(current.wave_height_m, units)}</strong>
            {current.sst_c !== null && (
              <>
                {" · "}Sea{" "}
                <strong className="marine-sst">{temperature(current.sst_c, units)}</strong>
              </>
            )}
          </p>
          <svg
            viewBox={`0 0 ${W} ${H}`}
            className="marine-spark"
            role="img"
            aria-label={`Model wave height for the next ${hours.length} hours`}
          >
            <path d={linePath(waves, x, y)} className="marine-spark-line" />
          </svg>
          <p className="marine-caveat">Model; not for navigation (Open-Meteo Marine).</p>
        </div>
      )}
    </section>
  );
}
