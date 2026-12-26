import { AlertBanner } from "./AlertBanner";
import { MarineCard } from "./coast/MarineCard";
import { RadarCard } from "./radar/RadarCard";
import { HistoryHeatmap } from "./history/HistoryHeatmap";
import { ClimateCard } from "./climate/ClimateCard";
import { WaterYearCard } from "./climate/WaterYearCard";
import { TideCard } from "./coast/TideCard";
import { Tideline } from "./coast/Tideline";
import { CardsPlaceholder, useFirstPaint } from "./FirstPaint";
import { Hero } from "./Hero";
import { Next48 } from "./Next48";
import { Outlook } from "./Outlook";
import { ProfileMenu } from "./profile/ProfileMenu";
import { SkyCard } from "./SkyCard";
import { ThemeProvider } from "./ThemeContext";
import { UnitsProvider } from "./UnitsContext";

export const PUBLIC_LOCATION_LABEL = "Greenbank, WA";

export function App() {
  const ready = useFirstPaint();
  return (
    <UnitsProvider>
      <ThemeProvider>
        <header className="shell-header">
          <div className="shell-heading">
            <h1 className="shell-title">
              Greenbank<span className="shell-state">, WA</span>
            </h1>
            <p className="shell-subtitle">Whidbey Island weather</p>
          </div>
          <ProfileMenu />
          <Tideline />
        </header>
        {!ready && <CardsPlaceholder />}
        <main className="shell-main dashboard" id="main" hidden={!ready}>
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
