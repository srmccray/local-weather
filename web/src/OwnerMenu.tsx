import { logout, navigation, resumeUrl } from "./api/session";
import { useOwner } from "./SessionGate";
import { forgetEverything } from "./offline/snapshot";

/** The signed-in owner and Sign out; the gate means there is no anonymous state (ADR-0026). */
export function OwnerMenu() {
  const owner = useOwner();
  const signOut = () => {
    void forgetEverything();
    logout()
      .catch(() => undefined)
      .finally(() => navigation.assign(resumeUrl("/")));
  };
  return (
    <span className="owner-menu">
      <span className="owner-menu-name">{owner?.email ?? "Owner"}</span>
      <button type="button" onClick={signOut}>
        Sign out
      </button>
    </span>
  );
}
