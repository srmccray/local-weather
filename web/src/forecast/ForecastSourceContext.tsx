/** The Forecast setting, Best or NWS (TASK-0120), and the read models it applies to. */
import { createContext, useContext, useMemo, useState, type ReactNode } from "react";
import { withViewTransition } from "../lib/viewTransition";
import { useReadModel, type ReadModelState } from "../useReadModel";
import {
  daysAsNws,
  hoursAsNws,
  loadForecastChoice,
  saveForecastChoice,
  type ForecastChoice,
} from "./selection";

const ForecastSourceContext = createContext<{
  choice: ForecastChoice;
  setChoice: (c: ForecastChoice) => void;
}>({ choice: "best", setChoice: () => undefined });

export function ForecastSourceProvider({ children }: { children: ReactNode }) {
  const [choice, setState] = useState<ForecastChoice>(() => loadForecastChoice());
  const setChoice = (next: ForecastChoice) => {
    saveForecastChoice(next);
    withViewTransition(() => setState(next));
  };
  return (
    <ForecastSourceContext.Provider value={{ choice, setChoice }}>
      {children}
    </ForecastSourceContext.Provider>
  );
}

export const useForecastSource = () => useContext(ForecastSourceContext);

/** `hourly.json`, with NWS's own values when the setting is NWS. */
export function useHourly(): ReadModelState<"hourly.json"> {
  const state = useReadModel("hourly.json");
  const { choice } = useForecastSource();
  const data = useMemo(
    () =>
      state.data && choice === "nws"
        ? { ...state.data, hours: hoursAsNws(state.data.hours) }
        : state.data,
    [state.data, choice],
  );
  return { ...state, data };
}

/** `daily.json`, with NWS's own highs, lows and rain chances when the setting is NWS. */
export function useDaily(): ReadModelState<"daily.json"> {
  const state = useReadModel("daily.json");
  const { choice } = useForecastSource();
  const data = useMemo(
    () =>
      state.data && choice === "nws"
        ? { ...state.data, days: daysAsNws(state.data.days) }
        : state.data,
    [state.data, choice],
  );
  return { ...state, data };
}

const OPTIONS: { value: ForecastChoice; label: string }[] = [
  { value: "best", label: "Best" },
  { value: "nws", label: "NWS" },
];

/** Best (the source that has done best here) or NWS; remembered on this device. */
export function ForecastToggle() {
  const { choice, setChoice } = useForecastSource();
  return (
    <div className="unit-toggle" role="group" aria-label="Forecast">
      {OPTIONS.map((o) => (
        <button
          key={o.value}
          type="button"
          aria-pressed={choice === o.value}
          onClick={() => setChoice(o.value)}
        >
          {o.label}
        </button>
      ))}
    </div>
  );
}
