import { HealthStatus } from "../features/health/HealthStatus";

export function HomePage() {
  return (
    <main>
      <h1>Live Freight Map</h1>
      <p>Foundation check. The map arrives in a later phase.</p>
      <HealthStatus />
    </main>
  );
}
