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
/** Preview tiles, one per backdrop (TASK-0113, ADR-0034 §3): a CSS thumbnail over the label. */
export function BackdropToggle() {
  const { backdrop, setBackdrop } = useBackdrop();
  return (
    <div className="backdrop-toggle" role="group" aria-label="Backdrop">
      {BACKDROPS.map((b) => (
        <button
          key={b.key}
          type="button"
          aria-pressed={backdrop === b.key}
          data-backdrop={b.key}
          onClick={() => setBackdrop(b.key)}
        >
          <span className="backdrop-thumb" aria-hidden="true" />
          <span className="backdrop-name">{b.label}</span>
        </button>
      ))}
    </div>
  );
}
