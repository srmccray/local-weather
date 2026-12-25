// Owner session over the Stateless Cookie BFF (ADR-0015), ported from movie-ranking-v2.
// Tokens live in HttpOnly cookies; the readable csrf_token is echoed as X-CSRF-Token on
// unsafe methods. Concurrent 401s share one POST /api/v1/auth/refresh (single flight).

export type Owner = { sub: string; email: string | null };

const UNSAFE_METHODS = new Set(["POST", "PUT", "PATCH", "DELETE"]);
const AUTH_CONTROL = ["/api/v1/auth/refresh", "/api/v1/auth/logout", "/api/v1/auth/login", "/api/v1/auth/callback"];

let refreshInFlight: Promise<boolean> | null = null;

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

export function loginUrl(returnTo: string = window.location.pathname): string {
  return `/api/v1/auth/login?${new URLSearchParams({ return_to: returnTo })}`;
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

export async function apiFetch<T>(path: string, init: RequestInit = {}, allowRefresh = true): Promise<T> {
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
  const canRefresh = allowRefresh && Boolean(readCsrfCookie()) && !AUTH_CONTROL.some((p) => path.startsWith(p));
  if (response.status === 401 && canRefresh && (await refreshSessionOnce())) {
    return apiFetch<T>(path, init, false);
  }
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

/** The signed-in owner, or null for an anonymous visitor or a refused account. */
export async function fetchOwner(): Promise<Owner | null> {
  try {
    return await apiFetch<Owner>("/api/v1/auth/me");
  } catch (error) {
    if (error instanceof ApiError && (error.status === 401 || error.status === 403)) return null;
    throw error;
  }
}

export function logout(): Promise<void> {
  return apiFetch<void>("/api/v1/auth/logout", { method: "POST" });
}
