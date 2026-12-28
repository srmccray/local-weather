import { useEffect } from "react";
import { useDialog } from "../AlertDialog";
import { fetchRecord, type RecordDoc } from "./api";
import { useFetch } from "./useFetch";

const stamp = new Intl.DateTimeFormat("en-US", {
  year: "numeric",
  month: "short",
  day: "numeric",
  hour: "numeric",
  minute: "2-digit",
  second: "2-digit",
  timeZone: "America/Los_Angeles",
  timeZoneName: "short",
});

const time = (iso: string | null | undefined) => (iso ? stamp.format(new Date(iso)) : "—");

function Provenance({ doc }: { doc: RecordDoc }) {
  const values = Object.entries(doc.values).filter(([, v]) => v !== null);
  const qc = doc.qc && typeof doc.qc === "object" ? Object.entries(doc.qc) : [];
  return (
    <>
      <dl className="record-facts">
        <dt>Source</dt>
        <dd>{doc.source}</dd>
        <dt>Observed</dt>
        <dd>{time(doc.observed_at)}</dd>
        <dt>Fetched</dt>
        <dd>{time(doc.fetched_at)}</dd>
        <dt>Revision</dt>
        <dd>{doc.revision}</dd>
        <dt>Run</dt>
        <dd>
          {doc.run
            ? `${doc.run.provider} #${doc.run.id}, ${doc.run.status}, started ${time(doc.run.started_at)} (${doc.run.rows_inserted} new, ${doc.run.rows_updated} updated)`
            : "Not found in the ledger"}
        </dd>
      </dl>
      <h3>Stored values</h3>
      <p className="explore-note">As stored, in SI units.</p>
      <table className="record-table">
        <tbody>
          {values.map(([k, v]) => (
            <tr key={k}>
              <th scope="row">{k}</th>
              <td>{String(v)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <h3>Quality control</h3>
      {qc.length === 0 ? (
        <p>No flags.</p>
      ) : (
        <ul className="record-qc">
          {qc.map(([k, v]) => (
            <li key={k}>
              {k}: {String(v)}
            </li>
          ))}
        </ul>
      )}
      <h3>What the provider sent</h3>
      {doc.archived ? (
        <details className="record-payload">
          <summary>Archived payload (location removed)</summary>
          <p className="explore-note">
            {doc.archived.url}, fetched {time(doc.archived.fetched_at)}
          </p>
          <pre tabIndex={0}>{JSON.stringify(doc.archived.payload, null, 2)}</pre>
        </details>
      ) : (
        <p>The archive holds no payload for this record.</p>
      )}
    </>
  );
}

/** The stored row behind a point, with its provenance (TASK-0079), in the day-sheet style. */
export function RecordSheet({
  pick,
  onClose,
}: {
  pick: { station: string; t: number } | null;
  onClose: () => void;
}) {
  const dialog = useDialog();
  const doc = useFetch(pick && `${pick.station}|${pick.t}`, (signal) =>
    fetchRecord(pick!.station, new Date(pick!.t), signal),
  );
  useEffect(() => {
    const el = dialog.ref.current;
    if (!el) return;
    if (pick && !el.open) dialog.open();
    if (!pick && el.open) dialog.close();
  }, [pick, dialog]);
  useEffect(() => {
    const el = dialog.ref.current;
    if (!el) return;
    el.addEventListener("close", onClose);
    return () => el.removeEventListener("close", onClose);
  }, [dialog.ref, onClose]);

  if (!pick)
    return <dialog ref={dialog.ref} className="day-sheet record-sheet" aria-label="Record" />;
  return (
    <dialog ref={dialog.ref} className="day-sheet record-sheet" aria-labelledby="record-title">
      <div className="record-head">
        <h2 id="record-title">
          {pick.station} at {time(new Date(pick.t).toISOString())}
        </h2>
        <button type="button" onClick={dialog.close}>
          Close
        </button>
      </div>
      {doc.loading && !doc.data && <p>Loading…</p>}
      {doc.error && <p role="alert">The record is unavailable right now.</p>}
      {doc.data && <Provenance doc={doc.data} />}
    </dialog>
  );
}
