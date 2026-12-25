import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import {
  fetchSession,
  logout,
  navigation,
  onSessionLost,
  resumeUrl,
  type Owner,
} from "./api/session";
import { OfflineNotice } from "./offline/OfflineNotice";
import { forgetEverything, gateOnFailure, OWNER_KEY, rememberedOwner } from "./offline/snapshot";

type GateState =
  | { kind: "checking" }
  | { kind: "owner"; owner: Owner }
  | { kind: "offline"; owner: Owner }
  | { kind: "signing-in" }
  | { kind: "refused" }
  | { kind: "unavailable" };

const OwnerContext = createContext<Owner | null>(null);

/** The signed-in owner; only rendered inside an open SessionGate. */
export function useOwner(): Owner | null {
  return useContext(OwnerContext);
}

/** Renders its children only for the signed-in owner (ADR-0026); never paints weather otherwise. */
export function SessionGate({ children }: { children: ReactNode }) {
  const [state, setState] = useState<GateState>({ kind: "checking" });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let live = true;
    fetchSession()
      .then((session) => {
        if (!live) return;
        if (session.kind === "owner") {
          remember(session.owner);
          return setState({ kind: "owner", owner: session.owner });
        }
        // Not the owner any more: keep no weather on this browser (TASK-0020).
        void forgetEverything();
        if (session.kind === "refused") return setState({ kind: "refused" });
        setState({ kind: "signing-in" });
        navigation.assign(resumeUrl());
      })
      .catch((error: unknown) => {
        if (!live) return;
        const remembered = rememberedOwner(readOwner());
        if (gateOnFailure(error, navigator.onLine, remembered) === "offline" && remembered) {
          return setState({ kind: "offline", owner: { sub: remembered.sub, email: null } });
        }
        setState({ kind: "unavailable" });
      });
    return () => {
      live = false;
    };
  }, [attempt]);

  const open = state.kind === "owner";
  const offline = state.kind === "offline";
  // Back online: check the session again, which also clears the offline notice.
  useEffect(() => {
    if (!offline) return;
    const retry = () => setAttempt((n) => n + 1);
    window.addEventListener("online", retry);
    return () => window.removeEventListener("online", retry);
  }, [offline]);
  useEffect(() => {
    if (!open) return;
    return onSessionLost(() => {
      setState({ kind: "signing-in" });
      navigation.assign(resumeUrl());
    });
  }, [open]);

  if (state.kind === "owner") {
    return <OwnerContext.Provider value={state.owner}>{children}</OwnerContext.Provider>;
  }
  if (state.kind === "offline") {
    return (
      <OwnerContext.Provider value={state.owner}>
        <OfflineNotice />
        {children}
      </OwnerContext.Provider>
    );
  }
  if (state.kind === "checking") return <DashboardSkeleton />;
  if (state.kind === "refused") {
    const signOut = () => {
      void forgetEverything();
      logout()
        .catch(() => undefined)
        .finally(() => navigation.assign(resumeUrl("/")));
    };
    return (
      <GateCard title="This site is private">
        <p>This account is not allowed to see this weather station.</p>
        <button type="button" onClick={signOut}>
          Sign out
        </button>
      </GateCard>
    );
  }
  if (state.kind === "unavailable") {
    return (
      <GateCard title="Service unavailable">
        <p>The sign-in service did not answer.</p>
        <button type="button" onClick={() => setAttempt((n) => n + 1)}>
          Retry
        </button>
      </GateCard>
    );
  }
  return (
    <GateCard title="Signing you in…">
      <p role="status">Taking you to sign-in.</p>
    </GateCard>
  );
}

function GateCard({ title, children }: { title: string; children: ReactNode }) {
  return (
    <main className="shell-main gate-main" id="main">
      <section className="placeholder-card gate-card" aria-labelledby="gate-heading">
        <h1 id="gate-heading">{title}</h1>
        {children}
      </section>
    </main>
  );
}

function readOwner(): string | null {
  try {
    return localStorage.getItem(OWNER_KEY);
  } catch {
    return null;
  }
}

function remember(owner: Owner): void {
  try {
    localStorage.setItem(OWNER_KEY, JSON.stringify({ sub: owner.sub }));
  } catch {
    /* storage disabled: offline launch is simply unavailable */
  }
}

/** Shown while the session check is pending (a cold Lambda can take seconds): no data. */
function DashboardSkeleton() {
  return (
    <main className="shell-main dashboard dashboard-skeleton" id="main" aria-busy="true">
      <h1 className="visually-hidden">Loading the dashboard</h1>
      <section className="hero hero-skeleton" aria-label="Loading current conditions">
        <div className="skeleton-block" />
      </section>
      {["Next 48 hours", "Next 7 days", "Tides"].map((label) => (
        <section key={label} className="card" aria-label={`Loading ${label}`}>
          <div className="skeleton-block" />
        </section>
      ))}
    </main>
  );
}
