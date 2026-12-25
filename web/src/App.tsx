import { AlertBanner } from "./AlertBanner";
import { MarineCard } from "./coast/MarineCard";
import { RadarCard } from "./radar/RadarCard";
import { HistoryHeatmap } from "./history/HistoryHeatmap";
import { ClimateCard } from "./climate/ClimateCard";
import { WaterYearCard } from "./climate/WaterYearCard";
import { TideCard } from "./coast/TideCard";
import { Hero } from "./Hero";
import { Next48 } from "./Next48";
import { Outlook } from "./Outlook";
import { OwnerMenu } from "./OwnerMenu";
import { SkyCard } from "./SkyCard";
import { StatusChip } from "./StatusChip";
import { ThemeProvider, ThemeToggle } from "./ThemeContext";
import { UnitToggle, UnitsProvider } from "./UnitsContext";

export const PUBLIC_LOCATION_LABEL = "Greenbank, WA";

export function App() {
  return (
    <UnitsProvider>
      <ThemeProvider>
        <header className="shell-header">
          <div>
            <h1 className="shell-title">{PUBLIC_LOCATION_LABEL}</h1>
            <p className="shell-subtitle">Whidbey Island weather</p>
          </div>
          <div className="shell-actions">
            <UnitToggle />
            <ThemeToggle />
            <StatusChip />
            <OwnerMenu />
          </div>
        </header>
        <main className="shell-main dashboard" id="main">
          <AlertBanner />
          <Hero />
          <Next48 />
          <Outlook />
          <TideCard />
          <RadarCard />
          <MarineCard />
          <SkyCard />
          <ClimateCard />
          <WaterYearCard />
          <HistoryHeatmap />
        </main>
      </ThemeProvider>
    </UnitsProvider>
  );
}
