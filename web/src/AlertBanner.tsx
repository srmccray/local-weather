import { useRef } from "react";
import { significance } from "./lib/outlook";
import { useReadModel } from "./useReadModel";

/** The first active alert above the hero; the full text in a dialog (TASK-0019). */
export function AlertBanner() {
  const { data } = useReadModel("alerts.json");
  const dialog = useRef<HTMLDialogElement>(null);
  const alerts = data?.alerts ?? [];
  const first = alerts[0];

  const open = () => {
    const el = dialog.current;
    if (!el) return;
    if (typeof el.showModal === "function") el.showModal();
    else el.setAttribute("open", "");
  };
  const close = () => {
    const el = dialog.current;
    if (!el) return;
    if (typeof el.close === "function") el.close();
    else el.removeAttribute("open");
  };

  return (
    // Always mounted, so a new alert is announced when it appears.
    <div className="alert-region" aria-live="polite">
      {first && (
        <>
          <button
            type="button"
            className="alert-banner"
            data-significance={significance(first)}
            onClick={open}
            aria-haspopup="dialog"
          >
            <strong>{first.event}</strong>
            <span className="alert-headline">{first.headline ?? first.area}</span>
            {alerts.length > 1 && <span className="alert-more">+{alerts.length - 1} more</span>}
          </button>
          <dialog ref={dialog} className="alert-dialog" aria-labelledby="alerts-title">
            <div className="alert-dialog-head">
              <h2 id="alerts-title">Active alerts</h2>
              <button type="button" onClick={close}>
                Close
              </button>
            </div>
            {alerts.map((a) => (
              <article key={a.id} data-significance={significance(a)}>
                <h3>{a.event}</h3>
                {a.headline && <p className="alert-dialog-headline">{a.headline}</p>}
                {a.description && <p className="alert-text">{a.description}</p>}
                {a.instruction && (
                  <>
                    <h4>What to do</h4>
                    <p className="alert-text">{a.instruction}</p>
                  </>
                )}
              </article>
            ))}
          </dialog>
        </>
      )}
    </div>
  );
}
