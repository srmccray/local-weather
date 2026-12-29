import { lazy, Suspense } from "react";
import { AlertBanner } from "./AlertBanner";
import { MarineCard } from "./coast/MarineCard";
import { RadarCard } from "./radar/RadarCard";
import { VerificationCard } from "./verification/VerificationCard";
import { HistoryHeatmap } from "./history/HistoryHeatmap";
import { ClimateCard } from "./climate/ClimateCard";
import { WaterYearCard } from "./climate/WaterYearCard";
import { GardenCard } from "./garden/GardenCard";
import { TideCard } from "./coast/TideCard";
import { Tideline } from "./coast/Tideline";
import { CardsPlaceholder, useFirstPaint } from "./FirstPaint";
import { useReveal } from "./lib/useReveal";
import { Hero } from "./Hero";
import { Next48 } from "./Next48";
import { Outlook } from "./Outlook";
import { ProfileMenu } from "./profile/ProfileMenu";
import { HeaderTemp, HeroSnapshotProvider } from "./layout/HeroSnapshot";
import { SectionNav } from "./layout/SectionNav";
import { SkyCard } from "./SkyCard";
import { ThemeProvider } from "./ThemeContext";
import { AmbientBackdrop } from "./backdrop/AmbientBackdrop";
import { BackdropProvider } from "./backdrop/BackdropContext";
import { UnitsProvider } from "./UnitsContext";
import { ForecastSourceProvider } from "./forecast/ForecastSourceContext";
import { useIsExplore } from "./explore/route";

/** The Data explorer, a separate chunk loaded only on `#/explore` (TASK-0076, ADR-0028). */
const Explorer = lazy(() => import("./explore/Explorer"));

export const PUBLIC_LOCATION_LABEL = "Greenbank, WA";

export function App() {
  const ready = useFirstPaint();
  const exploring = useIsExplore();
  useReveal(ready && !exploring);
  return (
    <UnitsProvider>
      <ForecastSourceProvider>
        <ThemeProvider>
          <BackdropProvider>
            <HeroSnapshotProvider>
              <header className="shell-header">
                <div className="shell-heading">
                  <h1 className="shell-title">
                    Greenbank<span className="shell-state">, WA</span>
                  </h1>
                  <p className="shell-subtitle">Whidbey Island weather</p>
                </div>
                <HeaderTemp />
                <ProfileMenu />
                <Tideline />
              </header>
              {exploring && (
                <Suspense fallback={<p className="shell-main">Loading the data explorer…</p>}>
                  <Explorer />
                </Suspense>
              )}
              {!exploring && ready && <AmbientBackdrop />}
              {!exploring && <SectionNav ready={ready} />}
              {!exploring && !ready && <CardsPlaceholder />}
              {!exploring && (
                <main className="shell-main dashboard" id="main" hidden={!ready}>
                  <section id="now" className="dash-section" aria-labelledby="now-heading">
                    <div className="section-grid">
                      <AlertBanner />
                      <Hero />
                      <Next48 />
                      <Outlook />
                    </div>
                  </section>
                  <section id="coast" className="dash-section" aria-labelledby="coast-heading">
                    <h2 id="coast-heading" className="section-title">
                      Coast
                    </h2>
                    <div className="section-grid">
                      <TideCard />
                      <MarineCard />
                      <RadarCard />
                    </div>
                  </section>
                  <section id="sky" className="dash-section" aria-labelledby="sky-section-heading">
                    <h2 id="sky-section-heading" className="section-title">
                      Sky
                    </h2>
                    <div className="section-grid">
                      <SkyCard />
                    </div>
                  </section>
                  <section
                    id="climate"
                    className="dash-section"
                    aria-labelledby="climate-section-heading"
                  >
                    <h2 id="climate-section-heading" className="section-title">
                      Climate
                    </h2>
                    <div className="section-grid">
                      <ClimateCard />
                      <WaterYearCard />
                      <GardenCard />
                      <HistoryHeatmap />
                      <VerificationCard />
                    </div>
                  </section>
                </main>
              )}
            </HeroSnapshotProvider>
          </BackdropProvider>
        </ThemeProvider>
      </ForecastSourceProvider>
    </UnitsProvider>
  );
}
