import { useHealth } from "./useHealth";

// Foundation-phase screen: proves browser, API and database are wired together.
// Strings move into the i18n catalogue with the real interface.
export function HealthStatus() {
  const { data, isPending, isError } = useHealth();

  if (isPending) return <p aria-busy="true">Checking services…</p>;
  if (isError) return <p role="alert">The API is not reachable.</p>;

  return (
    <section aria-label="Service status" aria-live="polite">
      <p>Status: {data.status}</p>
      <dl>
        <dt>Database</dt>
        <dd>{data.database}</dd>
        <dt>Redis</dt>
        <dd>{data.redis}</dd>
        <dt>Data source</dt>
        <dd>{data.data_source}</dd>
      </dl>
    </section>
  );
}
