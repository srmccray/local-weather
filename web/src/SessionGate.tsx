import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { fetchSession, logout, navigation, onSessionLost, resumeUrl, type Owner } from "./api/session";

type GateState =
  | { kind: "checking" }
  | { kind: "owner"; owner: Owner }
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
        if (session.kind === "owner") return setState({ kind: "owner", owner: session.owner });
        if (session.kind === "refused") return setState({ kind: "refused" });
        setState({ kind: "signing-in" });
        navigation.assign(resumeUrl());
      })
      .catch(() => live && setState({ kind: "unavailable" }));
    return () => {
      live = false;
    };
  }, [attempt]);

  const open = state.kind === "owner";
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
  if (state.kind === "refused") {
    const signOut = () => {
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
