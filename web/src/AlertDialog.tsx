import { useRef } from "react";
import type { Alert } from "./api/readModels";
import { significance } from "./lib/outlook";
import { severityOf, untilText } from "./lib/alerts";
import { SeverityIcon } from "./icons/SeverityIcon";

/** Open and close a `<dialog>`, falling back to the `open` attribute where unsupported. */
export function useDialog() {
  const ref = useRef<HTMLDialogElement>(null);
  const open = () => {
    const el = ref.current;
    if (!el) return;
    if (typeof el.showModal === "function") el.showModal();
    else el.setAttribute("open", "");
  };
  const close = () => {
    const el = ref.current;
    if (!el) return;
    if (typeof el.close === "function") el.close();
    else if (el.hasAttribute("open")) {
      // Native close() fires "close"; the fallback does too, so listeners behave the same.
      el.removeAttribute("open");
      el.dispatchEvent(new Event("close"));
    }
  };
  return { ref, open, close };
}

type Props = {
  alerts: Alert[];
  title: string;
  dialog: ReturnType<typeof useDialog>;
};

/** Every given alert's headline, description and instructions (TASK-0019). */
export function AlertDialog({ alerts, title, dialog }: Props) {
  const id = `alerts-title-${title.toLowerCase().replace(/\W+/g, "-")}`;
  return (
    <dialog ref={dialog.ref} className="alert-dialog" aria-labelledby={id}>
      <div className="alert-dialog-head">
        <h2 id={id}>{title}</h2>
        <button type="button" onClick={dialog.close}>
          Close
        </button>
      </div>
      {alerts.map((a) => (
        <article key={a.id} data-significance={significance(a)} data-severity={severityOf(a)}>
          <h3>
            <SeverityIcon severity={severityOf(a)} />
            {a.event}
            {untilText(a, new Date()) && (
              <span className="alert-until"> {untilText(a, new Date())}</span>
            )}
          </h3>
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
  );
}
