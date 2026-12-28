// Owner session over the Stateless Cookie BFF (ADR-0015), ported from movie-ranking-v2.
// Tokens live in HttpOnly cookies; the readable csrf_token is echoed as X-CSRF-Token on
// unsafe methods. Concurrent 401s share one POST /api/v1/auth/refresh (single flight).
// The site is private (ADR-0026): a session that is still 401 after refresh is "lost",
// and the gate sends the browser to /api/v1/auth/resume, which re-enters or signs in.

export type Owner = { sub: string; email: string | null };
export type Session = { kind: "owner"; owner: Owner } | { kind: "anonymous" } | { kind: "refused" };

const UNSAFE_METHODS = new Set(["POST", "PUT", "PATCH", "DELETE"]);
const AUTH_CONTROL = [
  "/api/v1/auth/refresh",
  "/api/v1/auth/logout",
  "/api/v1/auth/login",
  "/api/v1/auth/callback",
  "/api/v1/auth/resume",
];

let refreshInFlight: Promise<boolean> | null = null;
let sessionLost: (() => void) | null = null;

/** The browser boundary for full-page navigation; tests observe it instead of jsdom's. */
export const navigation = {
  assign(url: string): void {
    window.location.assign(url);
  },
};

export class ApiError extends Error {
  constructor(
    readonly status: number,
    detail: string,
  ) {
    super(detail);
  }
}

export function readCsrfCookie(): string {
  const match = document.cookie.match(/(?:^|;\s*)csrf_token=([^;]+)/);
  return match ? decodeURIComponent(match[1]) : "";
}

export function currentPath(): string {
  return window.location.pathname + window.location.search;
}

/** Silent re-entry: refreshes the session if it can, otherwise starts Google sign-in. */
export function resumeUrl(returnTo: string = currentPath()): string {
  return `/api/v1/auth/resume?${new URLSearchParams({ return_to: returnTo })}`;
}

/** Called when a request is still 401 after the refresh attempt; returns an unsubscribe. */
export function onSessionLost(handler: () => void): () => void {
  sessionLost = handler;
  return () => {
    if (sessionLost === handler) sessionLost = null;
  };
}

function refreshSessionOnce(): Promise<boolean> {
  refreshInFlight ??= fetch("/api/v1/auth/refresh", {
    method: "POST",
    headers: { "X-CSRF-Token": readCsrfCookie() },
    credentials: "same-origin",
  })
    .then((response) => response.ok)
    .catch(() => false)
    .finally(() => {
      refreshInFlight = null;
    });
  return refreshInFlight;
}

function isAuthControl(path: string): boolean {
  return AUTH_CONTROL.some((p) => path.startsWith(p));
}

export async function apiFetch<T>(
  path: string,
  init: RequestInit = {},
  allowRefresh = true,
): Promise<T> {
  const headers = new Headers(init.headers);
  headers.set("Accept", "application/json");
  if (UNSAFE_METHODS.has((init.method ?? "GET").toUpperCase())) {
    const csrf = readCsrfCookie();
    if (csrf) headers.set("X-CSRF-Token", csrf);
  }
  const response = await fetch(path, {
    ...init,
    headers,
    credentials: "same-origin",
  });
  // Without a csrf_token there was never a session, so an anonymous 401 skips refresh.
  const canRefresh = allowRefresh && Boolean(readCsrfCookie()) && !isAuthControl(path);
  if (response.status === 401 && canRefresh && (await refreshSessionOnce())) {
    return apiFetch<T>(path, init, false);
  }
  if (response.status === 401 && !isAuthControl(path)) sessionLost?.();
  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const problem = (await response.json()) as { detail?: string };
      if (problem.detail) detail = problem.detail;
    } catch {
      // not a Problem Details body
    }
    throw new ApiError(response.status, detail);
  }
  return response.status === 204 ? (undefined as T) : ((await response.json()) as T);
}

/** Who is here: the owner, nobody (401 after refresh) or a refused account (403). */
export async function fetchSession(): Promise<Session> {
  try {
    return { kind: "owner", owner: await apiFetch<Owner>("/api/v1/auth/me") };
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) return { kind: "anonymous" };
    if (error instanceof ApiError && error.status === 403) return { kind: "refused" };
    throw error;
  }
}

export function logout(): Promise<void> {
  return apiFetch<void>("/api/v1/auth/logout", { method: "POST" });
}
