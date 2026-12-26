import { useEffect, useState } from "react";
import { fetchHealth } from "./api/client";

export type ServiceState =
  { kind: "loading" } | { kind: "ok"; version: string } | { kind: "error" };

/** `/healthz` once per load; the profile button and its status row share the result. */
export function useServiceStatus(): ServiceState {
  const [state, setState] = useState<ServiceState>({ kind: "loading" });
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
  return state;
}

export function serviceLabel(state: ServiceState): string {
  return state.kind === "ok"
    ? `Service online · v${state.version}`
    : state.kind === "error"
      ? "Service unavailable"
      : "Checking service…";
}

export function StatusChip({ state }: { state: ServiceState }) {
  return (
    <span className="status-chip" role="status" aria-live="polite" data-state={state.kind}>
      {serviceLabel(state)}
    </span>
  );
}
