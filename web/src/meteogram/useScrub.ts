/**
 * Scrubbing the meteogram (TASK-0066). Keys move by the `keyTarget` table and pointer drags
 * snap to hours. Keyboard moves are announced by the slider's own `aria-valuetext`. Pointer
 * moves, which no focus announces, go to a polite live region at most once per `ANNOUNCE_MS`,
 * always ending on where the pointer stopped.
 */
import {
  useCallback,
  useEffect,
  useRef,
  useState,
  type KeyboardEvent,
  type PointerEvent,
} from "react";
import { indexAt } from "../lib/chart";
import { clampIndex, keyTarget, plotEdges, W } from "./layout";

export const ANNOUNCE_MS = 500;

export function useScrub(n: number, describe: (i: number) => string) {
  const [index, setIndex] = useState(0);
  const [announced, setAnnounced] = useState("");
  const last = useRef(0);
  const pending = useRef<number | null>(null);
  const timer = useRef<number | undefined>(undefined);
  const describeRef = useRef(describe);
  describeRef.current = describe;

  useEffect(() => () => window.clearTimeout(timer.current), []);

  const announce = useCallback((i: number) => {
    const now = Date.now();
    const say = (j: number) => {
      last.current = Date.now();
      pending.current = null;
      setAnnounced(describeRef.current(j));
    };
    if (now - last.current >= ANNOUNCE_MS) {
      say(i);
      return;
    }
    pending.current = i;
    window.clearTimeout(timer.current);
    timer.current = window.setTimeout(
      () => pending.current !== null && say(pending.current),
      ANNOUNCE_MS - (now - last.current),
    );
  }, []);

  const current = clampIndex(index, n);

  const onKeyDown = (e: KeyboardEvent) => {
    const to = keyTarget(e.key, current, n);
    if (to === undefined) return;
    e.preventDefault();
    setIndex(to);
  };

  const onPointer = (e: PointerEvent<SVGSVGElement>) => {
    if (e.type === "pointermove" && e.buttons === 0 && e.pointerType !== "mouse") return;
    const box = e.currentTarget.getBoundingClientRect();
    if (box.width === 0) return;
    const [left, right] = plotEdges(box.width);
    const i = indexAt(((e.clientX - box.left) / box.width) * W, left, right, n);
    if (i === current) return;
    setIndex(i);
    announce(i);
  };

  return { index: current, setIndex, onKeyDown, onPointer, announced };
}
