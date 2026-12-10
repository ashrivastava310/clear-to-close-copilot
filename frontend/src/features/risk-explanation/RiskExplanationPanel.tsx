import { BookOpen, Sparkles } from "lucide-react";

import { engineLabel } from "@/shared/lib/engine";
import { ErrorMessage } from "@/shared/ui";

import styles from "./RiskExplanationPanel.module.css";
import { isFeatureOff, useRiskExplanation } from "./useRiskExplanation";

interface Props {
  orderNumber: string;
  scoredAt: string;
}

/**
 * "Why is this order at risk?" in plain English (ADR-0012). The score and its drivers come from
 * the risk model; this only puts them into words. Renders nothing while the feature is off.
 */
export function RiskExplanationPanel({ orderNumber, scoredAt }: Props) {
  const explanation = useRiskExplanation(orderNumber, scoredAt);

  if (explanation.error) {
    return isFeatureOff(explanation.error) ? null : <ErrorMessage error={explanation.error} />;
  }
  const e = explanation.data;

  return (
    <section aria-labelledby="why-title" className={styles.panel} aria-busy={!e}>
      <h2 id="why-title" className={styles.title}>
        <Sparkles size={16} aria-hidden="true" /> Why this order is at risk
      </h2>
      {!e ? (
        <p className={styles.loading}>Writing the explanation… a local model can take a minute.</p>
      ) : (
        <>
          <p className={styles.summary}>{e.summary}</p>
          <p className={styles.next}>
            <b>Next step.</b> {e.next_step}
          </p>
          <p className={styles.meta}>
            {e.sources.length > 0 && (
              <span className={styles.sources}>
                <BookOpen size={13} aria-hidden="true" />
                {e.sources.map((s) => (
                  <span key={s.key} title={s.source} className={styles.source}>
                    {s.title}
                  </span>
                ))}
              </span>
            )}
            <span>{engineLabel(e.engine)} · explains the model's score, never changes it.</span>
          </p>
        </>
      )}
    </section>
  );
}
