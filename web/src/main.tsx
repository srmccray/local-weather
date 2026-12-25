import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { App } from "./App";
import { SessionGate } from "./SessionGate";
import "./styles/tokens.css";
import "./styles/shell.css";
import "./styles/dashboard.css";
import "./styles/hero.css";
import "./styles/chart.css";
import "./styles/sky.css";
import "./styles/outlook.css";
import "./styles/coast.css";
import "./styles/radar.css";
import "./styles/history.css";
import "./styles/climate.css";

const root = document.getElementById("root");
if (!root) throw new Error("missing #root");
createRoot(root).render(
  <StrictMode>
    <SessionGate>
      <App />
    </SessionGate>
  </StrictMode>,
);
