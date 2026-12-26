import type { Severity } from "../lib/alerts";

/** A shape per severity, so colour is never the only cue: triangle, diamond, circle (TASK-0071). */
export function SeverityIcon({ severity }: { severity: Severity }) {
  return (
    <svg viewBox="0 0 20 20" width="20" height="20" aria-hidden="true" className="severity-icon">
      {severity === "warning" && <path d="M10 2 L19 18 H1 Z" />}
      {severity === "watch" && <path d="M10 1 L19 10 L10 19 L1 10 Z" />}
      {severity === "advisory" && <circle cx="10" cy="10" r="8.5" />}
      <path
        className="severity-mark"
        d={severity === "advisory" ? "M10 9 V14 M10 6 V6.5" : "M10 7 V12 M10 14.5 V15"}
      />
    </svg>
  );
}
