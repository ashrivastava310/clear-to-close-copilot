import { ErrorMessage } from "@/shared/ui/ErrorMessage";

import { useSystemInfo } from "./useSystemInfo";

/** Shows whether the frontend can reach the backend. Reference feature for the structure. */
export function SystemStatusCard() {
  const { data, error, isPending } = useSystemInfo();

  if (isPending) return <p className="muted">Checking backend…</p>;
  if (error) return <ErrorMessage error={error} />;

  return (
    <section className="card" aria-label="System status">
      <h2>Backend connected</h2>
      <dl>
        <dt>Service</dt>
        <dd>{data.name}</dd>
        <dt>Version</dt>
        <dd>{data.version}</dd>
        <dt>Environment</dt>
        <dd>{data.environment}</dd>
        <dt>Data</dt>
        <dd>{data.synthetic_data_only ? "Synthetic only" : "Unknown"}</dd>
      </dl>
    </section>
  );
}
