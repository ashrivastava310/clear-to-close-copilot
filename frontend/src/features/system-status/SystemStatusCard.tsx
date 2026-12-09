import { CircleCheck } from "lucide-react";

import { ErrorMessage } from "@/shared/ui";

import styles from "./SystemStatusCard.module.css";
import { useSystemInfo } from "./useSystemInfo";

/** Shows whether the frontend can reach the backend. */
export function SystemStatusCard() {
  const { data, error, isPending } = useSystemInfo();

  if (isPending) return <p className="caption">Checking backend…</p>;
  if (error) return <ErrorMessage error={error} />;

  return (
    <section className={styles.status} aria-label="System status">
      <span className={styles.ok}>
        <CircleCheck size={18} aria-hidden="true" /> Backend connected
      </span>
      <span className={styles.item}>
        <span className="caption">Version</span>
        <span className="mono">{data.version}</span>
      </span>
      <span className={styles.item}>
        <span className="caption">Environment</span>
        <span className="mono">{data.environment}</span>
      </span>
      <span className={styles.item}>
        <span className="caption">Data</span>
        <span>{data.synthetic_data_only ? "Synthetic only" : "Unknown"}</span>
      </span>
    </section>
  );
}
