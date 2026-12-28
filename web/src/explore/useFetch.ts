import { useEffect, useState } from "react";

export type Fetched<T> = { data: T | null; loading: boolean; error: boolean };

/** ``load`` whenever ``key`` changes, aborting the previous request (TASK-0077). */
export function useFetch<T>(
  key: string | null,
  load: (signal: AbortSignal) => Promise<T>,
): Fetched<T> {
  const [state, setState] = useState<Fetched<T>>({
    data: null,
    loading: key !== null,
    error: false,
  });
  useEffect(() => {
    if (key === null) {
      setState({ data: null, loading: false, error: false });
      return;
    }
    const abort = new AbortController();
    setState((s) => ({ ...s, loading: true, error: false }));
    load(abort.signal)
      .then((data) => setState({ data, loading: false, error: false }))
      .catch(() => {
        if (!abort.signal.aborted) setState({ data: null, loading: false, error: true });
      });
    return () => abort.abort();
    // ``load`` closes over values that ``key`` already encodes.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);
  return state;
}

/** The element's content width, following resizes; ``fallback`` where ResizeObserver is absent. */
export function useWidth(el: HTMLElement | null, fallback = 640): number {
  const [width, setWidth] = useState(fallback);
  useEffect(() => {
    if (!el || typeof ResizeObserver === "undefined") return;
    const ro = new ResizeObserver(([entry]) => {
      const w = Math.round(entry.contentRect.width);
      if (w > 0) setWidth(w);
    });
    ro.observe(el);
    return () => ro.disconnect();
  }, [el]);
  return width;
}
