import { OwnerMenu } from "./OwnerMenu";
import { StatusChip } from "./StatusChip";

export const PUBLIC_LOCATION_LABEL = "Greenbank, WA";

export function App() {
  return (
    <>
      <header className="shell-header">
        <div>
          <h1 className="shell-title">{PUBLIC_LOCATION_LABEL}</h1>
          <p className="shell-subtitle">Whidbey Island weather</p>
        </div>
        <div className="shell-actions">
          <StatusChip />
          <OwnerMenu />
        </div>
      </header>
      <main className="shell-main" id="main">
        <section className="placeholder-card" aria-labelledby="now-heading">
          <h2 id="now-heading">Now</h2>
          <p>Current conditions arrive with the data pipeline.</p>
        </section>
      </main>
    </>
  );
}
