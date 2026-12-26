import { createContext, useContext, useState, type ReactNode } from "react";
import { loadUnits, saveUnits, type UnitSystem } from "./lib/units";
import { withViewTransition } from "./lib/viewTransition";

const UnitsContext = createContext<{
  units: UnitSystem;
  setUnits: (u: UnitSystem) => void;
}>({
  units: "US",
  setUnits: () => undefined,
});

export function UnitsProvider({ children }: { children: ReactNode }) {
  const [units, setState] = useState<UnitSystem>(() => loadUnits());
  const setUnits = (next: UnitSystem) => {
    saveUnits(next);
    withViewTransition(() => setState(next));
  };
  return <UnitsContext.Provider value={{ units, setUnits }}>{children}</UnitsContext.Provider>;
}

export const useUnits = () => useContext(UnitsContext);

/** US (°F, mph, inHg) or Metric (°C, m/s, hPa); remembered on this device. */
export function UnitToggle() {
  const { units, setUnits } = useUnits();
  return (
    <div className="unit-toggle" role="group" aria-label="Units">
      {(["US", "Metric"] as const).map((u) => (
        <button key={u} type="button" aria-pressed={units === u} onClick={() => setUnits(u)}>
          {u}
        </button>
      ))}
    </div>
  );
}
