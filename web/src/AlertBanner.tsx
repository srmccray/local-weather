import { AlertDialog, useDialog } from "./AlertDialog";
import { significance } from "./lib/outlook";
import { useReadModel } from "./useReadModel";

/** The first active alert above the hero; the full text in a dialog (TASK-0019). */
export function AlertBanner() {
  const { data } = useReadModel("alerts.json");
  const dialog = useDialog();
  const alerts = data?.alerts ?? [];
  const first = alerts[0];

  return (
    // Always mounted, so a new alert is announced when it appears.
    <div className="alert-region" aria-live="polite">
      {first && (
        <>
          <button
            type="button"
            className="alert-banner"
            data-significance={significance(first)}
            onClick={dialog.open}
            aria-haspopup="dialog"
          >
            <strong>{first.event}</strong>
            <span className="alert-headline">{first.headline ?? first.area}</span>
            {alerts.length > 1 && <span className="alert-more">+{alerts.length - 1} more</span>}
          </button>
          <AlertDialog alerts={alerts} title="Active alerts" dialog={dialog} />
        </>
      )}
    </div>
  );
}
