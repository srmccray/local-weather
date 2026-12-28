import { useEffect, useId, useRef, useState } from "react";
import { logout, navigation, resumeUrl } from "../api/session";
import { forgetEverything } from "../offline/snapshot";
import { useOwner } from "../SessionGate";
import { StatusChip, useServiceStatus, type ServiceState } from "../StatusChip";
import { ThemeToggle, useTheme } from "../ThemeContext";
import { UnitToggle } from "../UnitsContext";
import { BackdropToggle } from "../backdrop/BackdropContext";
import { resolveTheme } from "../lib/theme";

const supportsPopover = () =>
  typeof HTMLElement !== "undefined" && typeof HTMLElement.prototype.showPopover === "function";

export function initial(email: string | null | undefined): string {
  const c = email?.trim()[0];
  return c ? c.toUpperCase() : "?";
}

function triggerLabel(state: ServiceState): string {
  return state.kind === "error"
    ? "Profile and settings (service unavailable)"
    : "Profile and settings";
}

/**
 * The avatar button and its menu: owner, units, theme, service status and Sign out
 * (TASK-0061). A native popover where supported, otherwise a `data-open` panel with
 * the same dismissal rules.
 */
export function ProfileMenu() {
  const owner = useOwner();
  const service = useServiceStatus();
  const { choice, almanac } = useTheme();
  const [open, setOpen] = useState(false);
  const trigger = useRef<HTMLButtonElement>(null);
  const panel = useRef<HTMLDivElement>(null);
  const id = useId();
  const native = useRef(supportsPopover());

  const close = (refocus: boolean) => {
    setOpen(false);
    if (refocus) trigger.current?.focus();
  };

  // React 18 has no `popover` prop: set it once on mount.
  useEffect(() => {
    if (native.current) panel.current?.setAttribute("popover", "auto");
  }, []);

  // Keep a native popover in step with React state.
  useEffect(() => {
    const el = panel.current;
    if (!el || !native.current) return;
    const shown = el.matches(":popover-open");
    if (open && !shown) el.showPopover();
    if (!open && shown) el.hidePopover();
  }, [open]);

  useEffect(() => {
    const el = panel.current;
    if (!el || !native.current) return;
    const onToggle = (event: Event) => {
      if ((event as ToggleEvent).newState === "closed") {
        setOpen(false);
        const active = document.activeElement;
        if (!active || active === document.body || el.contains(active)) trigger.current?.focus();
      }
    };
    el.addEventListener("toggle", onToggle);
    return () => el.removeEventListener("toggle", onToggle);
  }, []);

  // Fallback light dismiss, and focus into the panel on open.
  useEffect(() => {
    if (!open) return;
    panel.current?.querySelector<HTMLElement>("button")?.focus();
    if (native.current) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") close(true);
    };
    const onPointer = (e: PointerEvent) => {
      const t = e.target as Node;
      if (!panel.current?.contains(t) && !trigger.current?.contains(t)) close(false);
    };
    document.addEventListener("keydown", onKey);
    document.addEventListener("pointerdown", onPointer);
    return () => {
      document.removeEventListener("keydown", onKey);
      document.removeEventListener("pointerdown", onPointer);
    };
  }, [open]);

  const onBlur = (e: React.FocusEvent) => {
    const next = e.relatedTarget as Node | null;
    if (next && !panel.current?.contains(next) && !trigger.current?.contains(next)) close(false);
  };

  const signOut = () => {
    close(true);
    void forgetEverything();
    logout()
      .catch(() => undefined)
      .finally(() => navigation.assign(resumeUrl("/")));
  };

  const now = resolveTheme("System", new Date(), almanac.data?.days ?? null);
  const hint =
    choice === "System" && now
      ? `Now: ${now} (${now === "night" ? "after civil dusk" : "after civil dawn"})`
      : null;

  return (
    <>
      <button
        ref={trigger}
        type="button"
        className="profile-trigger"
        aria-label={triggerLabel(service)}
        aria-haspopup="dialog"
        aria-expanded={open}
        aria-controls={id}
        data-service={service.kind}
        onClick={() => setOpen((o) => !o)}
      >
        <span aria-hidden="true">{initial(owner?.email)}</span>
      </button>
      <div
        ref={panel}
        id={id}
        className="profile-panel"
        role="dialog"
        aria-label="Profile and settings"
        data-open={String(open)}
        onBlur={onBlur}
      >
        <p className="profile-owner">{owner?.email ?? "Owner"}</p>
        <div className="profile-row">
          <span className="profile-label">Units</span>
          <UnitToggle />
        </div>
        <div className="profile-row">
          <span className="profile-label">Theme</span>
          <ThemeToggle />
          {hint && <span className="profile-hint">{hint}</span>}
        </div>
        <div className="profile-row">
          <span className="profile-label">Backdrop</span>
          <BackdropToggle />
        </div>
        <div className="profile-row profile-service">
          <StatusChip state={service} />
        </div>
        <a className="profile-link" href="#/explore" onClick={() => close(false)}>
          Data explorer
        </a>
        <button type="button" className="profile-signout" onClick={signOut}>
          Sign out
        </button>
      </div>
    </>
  );
}
