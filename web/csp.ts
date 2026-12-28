/**
 * The policy in `infra/csp.json` as a header value (TASK-0053). The Vite servers use it here and
 * the CDK stack builds the same string, so the test servers send what prod sends.
 */
import policy from "../infra/csp.json" with { type: "json" };

export type Directives = Record<string, string[]>;

export const CSP_DIRECTIVES: Directives = policy.directives;
/** While true the edge sends `Content-Security-Policy-Report-Only` (the rollout step). */
export const CSP_REPORT_ONLY: boolean = policy.reportOnly;

/** `default-src 'self'; ...`, with `extra` sources appended to the named directives. */
export function cspHeader(directives: Directives = CSP_DIRECTIVES, extra: Directives = {}): string {
  return Object.entries(directives)
    .map(([name, sources]) => [name, ...sources, ...(extra[name] ?? [])].join(" "))
    .join("; ");
}
