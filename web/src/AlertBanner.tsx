import { useEffect, useMemo, useRef } from "react";
import { AlertDialog, useDialog } from "./AlertDialog";
import { SeverityIcon } from "./icons/SeverityIcon";
import { bannerArea, rankAlerts, severityOf, unseenIds, untilText } from "./lib/alerts";
import { significance } from "./lib/outlook";
import { loadSeen, saveSeen } from "./lib/seenAlerts";
import { useReadModel } from "./useReadModel";

/** The most severe active alert above the hero; every alert in a dialog (TASK-0019, 0071). */
export function AlertBanner() {
  const { data } = useReadModel("alerts.json");
  const dialog = useDialog();
  const alerts = useMemo(() => rankAlerts(data?.alerts ?? []), [data]);
  const first = alerts[0];
  // A new alert since the last visit pulses once: what was seen is read once per page load,
  // and the current ids are saved for the next one.
  const seenAtLoad = useRef<Set<string> | null>(null);
  seenAtLoad.current ??= loadSeen();
  const fresh = new Set(unseenIds(alerts, seenAtLoad.current));
  const ids = alerts.map((a) => a.id).join(" ");
  useEffect(() => {
    if (ids) saveSeen(ids.split(" "));
  }, [ids]);

  const severity = first ? severityOf(first) : null;
  const until = first ? untilText(first, new Date()) : null;
  const area = first ? bannerArea(first.area) : "";
  return (
    // Always mounted, so a new alert is announced when it appears.
    <div className="alert-region" aria-live="polite">
      {first && severity && (
        <>
          <button
            type="button"
            className="alert-banner"
            data-severity={severity}
            data-significance={significance(first)}
            data-pulse={fresh.has(first.id) ? "true" : undefined}
            onClick={dialog.open}
            aria-haspopup="dialog"
          >
            <SeverityIcon severity={severity} />
            <strong>{first.event}</strong>
            {until && <span className="alert-until">{until}</span>}
            {area && <span className="alert-area">{area}</span>}
            {alerts.length > 1 && <span className="alert-more">+{alerts.length - 1} more</span>}
          </button>
          <AlertDialog alerts={alerts} title="Active alerts" dialog={dialog} />
        </>
      )}
    </div>
  );
}
