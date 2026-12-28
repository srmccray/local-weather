import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { BACKDROPS, readBackdrop, saveBackdrop, type Backdrop } from "./choice";

type Value = { backdrop: Backdrop; setBackdrop: (b: Backdrop) => void };

const BackdropContext = createContext<Value>({ backdrop: "minimal", setBackdrop: () => {} });

const storage = () => (typeof window === "undefined" ? null : window.localStorage);

/** The chosen backdrop, saved per device and mirrored to `html[data-backdrop]` for the plates. */
export function BackdropProvider({ children }: { children: ReactNode }) {
  const [backdrop, setChoice] = useState<Backdrop>(() => readBackdrop(storage()));
  useEffect(() => {
    document.documentElement.dataset.backdrop = backdrop;
  }, [backdrop]);
  const setBackdrop = (b: Backdrop) => {
    saveBackdrop(storage(), b);
    setChoice(b);
  };
  return (
    <BackdropContext.Provider value={{ backdrop, setBackdrop }}>
      {children}
    </BackdropContext.Provider>
  );
}

export const useBackdrop = () => useContext(BackdropContext);

/** The picker row in the profile menu (TASK-0091). */
export function BackdropToggle() {
  const { backdrop, setBackdrop } = useBackdrop();
  return (
    <div className="unit-toggle backdrop-toggle" role="group" aria-label="Backdrop">
      {BACKDROPS.map((b) => (
        <button
          key={b.key}
          type="button"
          aria-pressed={backdrop === b.key}
          data-backdrop={b.key}
          onClick={() => setBackdrop(b.key)}
        >
          <span className="backdrop-swatch" aria-hidden="true" />
          {b.label}
        </button>
      ))}
    </div>
  );
}
