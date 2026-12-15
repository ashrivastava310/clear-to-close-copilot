import type { ReactNode } from "react";

import styles from "./Briefing.module.css";

export interface BriefingFigure {
  value: string;
  label: string;
}

interface BriefingProps {
  overline: string;
  /** Wrap the one or two words that matter in <em> to colour them. */
  headline: ReactNode;
  figures?: BriefingFigure[];
  action?: ReactNode;
  /** A short greeting instead of a full headline; leaves room for content that overlaps the band. */
  compact?: boolean;
}

/** The plain-English briefing at the top of a page, shown inside the brand band. */
export function Briefing({ overline, headline, figures = [], action, compact }: BriefingProps) {
  return (
    <section
      className={`page ${styles.briefing}`}
      data-compact={compact ? "true" : undefined}
      aria-label="Briefing"
    >
      <div className={styles.card}>
        <p className={styles.overline}>{overline}</p>
        <h1 className={styles.headline}>{headline}</h1>
        {(figures.length > 0 || action) && (
          <div className={styles.figures}>
            {figures.map((f) => (
              <div key={f.label} className={styles.figure}>
                <strong>{f.value}</strong>
                <span>{f.label}</span>
              </div>
            ))}
            {action && <div className={styles.action}>{action}</div>}
          </div>
        )}
      </div>
    </section>
  );
}
