import { useEffect, useState } from "react";
import { fetchHealth } from "./api/client";

type State = { kind: "loading" } | { kind: "ok"; version: string } | { kind: "error" };

export function StatusChip() {
  const [state, setState] = useState<State>({ kind: "loading" });

  useEffect(() => {
    const controller = new AbortController();
    fetchHealth(controller.signal)
      .then((health) => setState({ kind: "ok", version: health.version }))
      .catch((error: unknown) => {
        if (!(error instanceof DOMException && error.name === "AbortError")) {
          setState({ kind: "error" });
        }
      });
    return () => controller.abort();
  }, []);

  const label =
    state.kind === "ok"
      ? `Service online · v${state.version}`
      : state.kind === "error"
        ? "Service unavailable"
        : "Checking service…";

  return (
    <span className="status-chip" role="status" aria-live="polite" data-state={state.kind}>
      {label}
    </span>
  );
}
