import type { ForecastDay } from "../api/readModels";
import { localDate } from "../lib/chart";
import { useReadModel } from "../useReadModel";
import { noneText, windowText } from "./plannerText";

type Props = {
  days: ForecastDay[];
  onOpen: (index: number, opener: HTMLElement) => void;
  now?: Date;
};

/** The next window per activity (TASK-0085); a window opens its day's sheet. */
export function GoodDay({ days, onOpen, now = new Date() }: Props) {
  const { data } = useReadModel("planner.json");
  const activities = data?.activities;
  if (!activities?.length) return null;
  return (
    <section className="good-day" aria-labelledby="good-day-heading">
      <h4 id="good-day-heading">Good day for…</h4>
      <ul>
        {activities.map((a) => {
          const next = a.windows[0];
          if (!next) {
            return (
              <li key={a.name} data-activity={a.name}>
                {noneText(a, data?.horizon, now)}
              </li>
            );
          }
          const text = windowText(next, now);
          const index = days.findIndex((d) => d.day === localDate(next.start));
          return (
            <li key={a.name} data-activity={a.name}>
              <span className="good-day-label">{a.label}:</span>{" "}
              {index < 0 ? (
                text
              ) : (
                <button
                  type="button"
                  className="good-day-window"
                  aria-haspopup="dialog"
                  aria-label={`${a.label}: ${text}. Open that day`}
                  onClick={(e) => onOpen(index, e.currentTarget)}
                >
                  {text}
                </button>
              )}
            </li>
          );
        })}
      </ul>
    </section>
  );
}
