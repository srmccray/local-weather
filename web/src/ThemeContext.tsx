import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import type { ReadModelState } from "./useReadModel";
import { useReadModel } from "./useReadModel";
import { loadTheme, resolveTheme, saveTheme, type ThemeChoice } from "./lib/theme";
import type { SkyDay } from "./api/readModels";
import { withViewTransition } from "./lib/viewTransition";

type Value = {
  choice: ThemeChoice;
  setChoice: (c: ThemeChoice) => void;
  /** `almanac.json`, loaded once for the theme and the sky card. */
  almanac: ReadModelState<"almanac.json">;
};

const ThemeContext = createContext<Value | null>(null);

export function useTheme(): Value {
  const value = useContext(ThemeContext);
  if (!value) throw new Error("useTheme outside ThemeProvider");
  return value;
}

/** The almanac's days when a `ThemeProvider` is above, else none (for cards rendered alone). */
export function useAlmanacDays(): SkyDay[] {
  return useContext(ThemeContext)?.almanac.data?.days ?? [];
}

/** Applies `data-theme` and re-evaluates it each minute and when the tab returns. */
export function ThemeProvider({ children }: { children: ReactNode }) {
  const almanac = useReadModel("almanac.json");
  const [choice, setState] = useState<ThemeChoice>(() => loadTheme());
  const [tick, setTick] = useState(0);

  useEffect(() => {
    const timer = window.setInterval(() => setTick((n) => n + 1), 60_000);
    const onVisible = () => {
      if (document.visibilityState === "visible") setTick((n) => n + 1);
    };
    document.addEventListener("visibilitychange", onVisible);
    return () => {
      window.clearInterval(timer);
      document.removeEventListener("visibilitychange", onVisible);
    };
  }, []);

  const days = almanac.data?.days ?? null;
  useEffect(() => {
    const theme = resolveTheme(choice, new Date(), days);
    const root = document.documentElement;
    if (theme) root.dataset.theme = theme;
    else delete root.dataset.theme;
  }, [choice, days, tick]);

  const setChoice = (next: ThemeChoice) => {
    saveTheme(next);
    withViewTransition(() => setState(next));
  };
  return (
    <ThemeContext.Provider value={{ choice, setChoice, almanac }}>{children}</ThemeContext.Provider>
  );
}

export function ThemeToggle() {
  const { choice, setChoice } = useTheme();
  return (
    <div className="unit-toggle" role="group" aria-label="Theme">
      {(["System", "Day", "Night"] as const).map((c) => (
        <button key={c} type="button" aria-pressed={choice === c} onClick={() => setChoice(c)}>
          {c}
        </button>
      ))}
    </div>
  );
}
