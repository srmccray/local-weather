/** Load a read model and keep it current (TASK-0017): every 5 min and when the tab returns. */
import { useCallback, useEffect, useRef, useState } from "react";
import { fetchReadModel, type ReadModelName, type ReadModels } from "./api/readModels";

export const REFRESH_MS = 5 * 60_000;

export type ReadModelState<N extends ReadModelName> = {
  data: ReadModels[N] | null;
  /** The last fetch failed; ``data`` is then the last good document, if any. */
  error: boolean;
  loading: boolean;
};

export function useReadModel<N extends ReadModelName>(name: N): ReadModelState<N> {
  const [state, setState] = useState<ReadModelState<N>>({
    data: null,
    error: false,
    loading: true,
  });
  const controller = useRef<AbortController | null>(null);

  const load = useCallback(() => {
    controller.current?.abort();
    const current = new AbortController();
    controller.current = current;
    fetchReadModel(name, current.signal)
      .then((data) => setState({ data, error: false, loading: false }))
      .catch((error: unknown) => {
        if (error instanceof DOMException && error.name === "AbortError") return;
        setState((previous) => ({
          data: previous.data,
          error: true,
          loading: false,
        }));
      });
  }, [name]);

  useEffect(() => {
    load();
    const timer = window.setInterval(load, REFRESH_MS);
    const onVisible = () => {
      if (document.visibilityState === "visible") load();
    };
    document.addEventListener("visibilitychange", onVisible);
    return () => {
      window.clearInterval(timer);
      document.removeEventListener("visibilitychange", onVisible);
      controller.current?.abort();
    };
  }, [load]);

  return state;
}
