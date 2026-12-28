import { ChartTable } from "../charts/ChartTable";
import { temperature } from "../lib/units";
import { useUnits } from "../UnitsContext";
import { useReadModel } from "../useReadModel";
import { chillText, dayLabel, gddText } from "./text";

/** The season so far and the soil (TASK-0083): degree days, chill hours, 6 cm soil. */
export function GardenCard() {
  const { data, loading } = useReadModel("garden.json");
  const { units } = useUnits();
  if (!data?.gdd || !data.chill) {
    return (
      <section className="card garden-card" aria-labelledby="garden-heading" aria-busy={loading}>
        <h3 id="garden-heading">Garden</h3>
        {!loading && <p>The garden numbers are unavailable right now.</p>}
      </section>
    );
  }
  const soil = data.soil;
  const days = soil?.days.filter((d) => d.mean_c !== null) ?? [];
  return (
    <section className="card garden-card" aria-labelledby="garden-heading">
      <h3 id="garden-heading">Garden</h3>
      <p className="garden-gdd">{gddText(data.gdd, units)}</p>
      {data.gdd.missing > 0 && (
        <p className="climate-station">
          {data.gdd.missing} {data.gdd.missing === 1 ? "day has" : "days have"} no high or low.
        </p>
      )}
      <p className="garden-chill">{chillText(data.chill)}</p>
      {soil && (
        <>
          <p className="garden-soil">
            Soil at {soil.depth_cm} cm: <strong>{temperature(soil.now_c, units)}</strong> now
          </p>
          {days.length > 0 && (
            <>
              <ol className="garden-strip" aria-label="Soil temperature, daily mean">
                {days.map((d) => (
                  <li key={d.date}>
                    <span className="garden-day">{dayLabel(d.date)}</span>
                    <span className="garden-value">{temperature(d.mean_c, units)}</span>
                  </li>
                ))}
              </ol>
              <ChartTable
                caption={`Soil temperature at ${soil.depth_cm} cm, daily mean`}
                columns={["Day", "Mean"]}
                rows={days.map((d) => ({
                  key: d.date,
                  cells: [d.date, temperature(d.mean_c, units)],
                }))}
              />
            </>
          )}
        </>
      )}
      <p className="climate-station">
        Degree days: base 50°F, capped at 86°F. Chill hours: at or below 45°F. Town-level model
        data.
      </p>
    </section>
  );
}
