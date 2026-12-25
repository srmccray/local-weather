import { useEffect, useState } from "react";
import { fetchOwner, loginUrl, logout, type Owner } from "./api/session";

type State = { kind: "loading" } | { kind: "anonymous" } | { kind: "owner"; owner: Owner };

/** Sign-in for the owner only; the public dashboard never needs it (ADR-0015). */
export function OwnerMenu() {
  const [state, setState] = useState<State>({ kind: "loading" });

  useEffect(() => {
    let live = true;
    fetchOwner()
      .then((owner) => live && setState(owner ? { kind: "owner", owner } : { kind: "anonymous" }))
      .catch(() => live && setState({ kind: "anonymous" }));
    return () => {
      live = false;
    };
  }, []);

  if (state.kind === "loading") return null;
  if (state.kind === "anonymous") {
    return (
      <a className="owner-menu" href={loginUrl()}>
        Owner sign in
      </a>
    );
  }
  const signOut = () => {
    logout()
      .catch(() => undefined)
      .finally(() => setState({ kind: "anonymous" }));
  };
  return (
    <span className="owner-menu">
      <span className="owner-menu-name">{state.owner.email ?? "Owner"}</span>
      <button type="button" onClick={signOut}>
        Sign out
      </button>
    </span>
  );
}
