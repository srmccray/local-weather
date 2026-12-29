import { useEffect, useId, useRef, useState } from "react";
import { logout, navigation, resumeUrl } from "../api/session";
import { forgetEverything } from "../offline/snapshot";
import { useOwner } from "../SessionGate";
import { StatusChip, useServiceStatus, type ServiceState } from "../StatusChip";
import { ThemeToggle, useTheme } from "../ThemeContext";
import { UnitToggle } from "../UnitsContext";
import { BackdropToggle } from "../backdrop/BackdropContext";
import { ForecastToggle } from "../forecast/ForecastSourceContext";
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
 * The avatar button and its menu (TASK-0061), in groups (TASK-0112, ADR-0034): who is signed
 * in and the service status, Display (units, theme, backdrop), places to go, then Sign out. A
 * native popover where supported, otherwise a `data-open` panel with the same dismissal rules.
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
        // After the click's own focus change: a light dismiss runs on pointerdown, and the
        // mousedown that follows would move focus to the body (TASK-0114).
        window.setTimeout(() => {
          const active = document.activeElement;
          if (!active || active === document.body || el.contains(active)) trigger.current?.focus();
        }, 0);
      }
    };
    el.addEventListener("toggle", onToggle);
    return () => el.removeEventListener("toggle", onToggle);
  }, []);

  // Fallback light dismiss, and focus into the panel on open.
  useEffect(() => {
    if (!open) return;
    // The first control, not the phone sheet's Close handle (TASK-0114).
    panel.current?.querySelector<HTMLElement>("button:not(.profile-handle)")?.focus();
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
      {/* The phone sheet's scrim (TASK-0114). A real element, because a popover's ::backdrop
          lets taps through to the links below it. A tap here is an outside tap and closes. */}
      <div className="profile-scrim" data-open={String(open)} aria-hidden="true" />
      <div
        ref={panel}
        id={id}
        className="profile-panel"
        role="dialog"
        aria-label="Profile and settings"
        data-open={String(open)}
        onBlur={onBlur}
      >
        <button
          type="button"
          className="profile-handle"
          aria-label="Close"
          onClick={() => close(true)}
        />
        <header className="profile-identity">
          <span className="profile-avatar" aria-hidden="true">
            {initial(owner?.email)}
          </span>
          <div className="profile-who">
            <p className="profile-signed-in">Signed in as</p>
            <p className="profile-owner">{owner?.email ?? "Owner"}</p>
            <StatusChip state={service} />
          </div>
        </header>
        <section className="profile-group" aria-labelledby={`${id}-display`}>
          <h2 className="profile-group-title" id={`${id}-display`}>
            Display
          </h2>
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
            <span className="profile-label">Forecast</span>
            <ForecastToggle />
          </div>
          <div className="profile-row">
            <span className="profile-label">Backdrop</span>
            <BackdropToggle />
          </div>
        </section>
        <nav className="profile-group profile-places" aria-label="Go to">
          <a className="profile-link" href="#/explore" onClick={() => close(false)}>
            <span>Data explorer</span>
            <span className="profile-chevron" aria-hidden="true">
              ›
            </span>
          </a>
        </nav>
        <div className="profile-group profile-end">
          <button type="button" className="profile-signout" onClick={signOut}>
            Sign out
          </button>
        </div>
      </div>
    </>
  );
}
