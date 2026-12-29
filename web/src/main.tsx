import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { App } from "./App";
import { SessionGate } from "./SessionGate";
import "./styles/tokens.css";
import "./styles/motion.css";
import "./styles/shell.css";
import "./styles/profile.css";
import "./styles/profile-controls.css";
import "./styles/layout.css";
import "./styles/day-sheet.css";
import "./styles/garden.css";
import "./styles/nowcast.css";
import "./styles/backdrop.css";
import "./styles/alerts.css";
import "./styles/a11y.css";
import "./styles/tideline.css";
import "./styles/dashboard.css";
import "./styles/hero.css";
import "./styles/hero-phone.css";
import "./styles/sky-hero.css";
import "./styles/chart.css";
import "./styles/sky.css";
import "./styles/outlook.css";
import "./styles/icons.css";
import "./styles/coast.css";
import "./styles/radar.css";
import "./styles/history.css";
import "./styles/climate.css";
import "./styles/verification.css";
import "./styles/offline.css";

const root = document.getElementById("root");
if (!root) throw new Error("missing #root");
createRoot(root).render(
  <StrictMode>
    <SessionGate>
      <App />
    </SessionGate>
  </StrictMode>,
);

// The offline shell (TASK-0020): production builds only, so the dev server is never cached.
if (__SERVICE_WORKER__ && "serviceWorker" in navigator && window.isSecureContext) {
  window.addEventListener("load", () => {
    navigator.serviceWorker.register("/sw.js").catch(() => undefined);
  });
}
