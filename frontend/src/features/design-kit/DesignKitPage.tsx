import { ArrowRight } from "lucide-react";

import { BandContent } from "@/app/layout/bandSlot";
import { Briefing } from "@/app/layout/Briefing";
import { Button, CauseTag, RiskBadge, RiskValue } from "@/shared/ui";

import styles from "./DesignKitPage.module.css";

const SWATCHES = [
  ["Navy", "--brand-800"],
  ["Royal", "--brand-500"],
  ["Mist", "--bg"],
  ["White", "--surface"],
  ["Line", "--line"],
  ["Charcoal", "--ink"],
  ["Slate", "--ink-2"],
  ["Steel", "--link"],
  ["High", "--risk-high"],
  ["Medium", "--risk-medium"],
  ["Low", "--risk-low"],
] as const;

/** Living reference of the design system (docs/design-system.md). */
export function DesignKitPage() {
  return (
    <>
      <BandContent>
        <Briefing
          overline="Design kit · reference for every screen"
          headline={
            <>
              One language for every module: <em>clear</em>, calm and quick to act on.
            </>
          }
          figures={[
            { value: "3", label: "type families, all open source" },
            { value: "11", label: "colour tokens" },
            { value: "0", label: "paid resources" },
          ]}
        />
      </BandContent>
      <div className={`page ${styles.body}`}>
        <section className={styles.section} aria-labelledby="kit-colour">
          <h2 id="kit-colour">Colour</h2>
          <div className={styles.swatches}>
            {SWATCHES.map(([name, token]) => (
              <div key={token}>
                <div className={styles.swatch} style={{ background: `var(${token})` }} />
                <div className={styles.swatchName}>{name}</div>
                <div className="caption">{token}</div>
              </div>
            ))}
          </div>
        </section>

        <section className={styles.section} aria-labelledby="kit-type">
          <h2 id="kit-type">Type</h2>
          <div className={styles.typeRow}>
            <span className="caption">Display · Plus Jakarta Sans</span>
            <span
              style={{
                fontFamily: "var(--font-display)",
                fontSize: 40,
                fontWeight: 700,
                letterSpacing: "-0.03em",
              }}
            >
              Six closings are drifting.
            </span>
          </div>
          <div className={styles.typeRow}>
            <span className="caption">Interface · Plus Jakarta Sans</span>
            <span>Payoff statement not received — requested 8 days ago</span>
          </div>
          <div className={styles.typeRow}>
            <span className="caption">Data · Geist Mono</span>
            <span className="mono">CTC-01042 · +18 pts · Thu 17 Dec · $412,000</span>
          </div>
        </section>

        <section className={styles.section} aria-labelledby="kit-risk">
          <h2 id="kit-risk">Risk and causes</h2>
          <div className={styles.row}>
            <RiskBadge tier="HIGH" />
            <RiskBadge tier="MEDIUM" />
            <RiskBadge tier="LOW" />
            <RiskValue probability={0.82} />
            <RiskValue probability={0.47} />
            <RiskValue probability={0.12} />
          </div>
          <div className={styles.row}>
            <CauseTag cause="TITLE" />
            <CauseTag cause="CONDITIONS" />
            <CauseTag cause="TAXES" />
            <CauseTag cause="DOCUMENTS" />
            <CauseTag cause="NONE" />
          </div>
        </section>

        <section className={styles.section} aria-labelledby="kit-actions">
          <h2 id="kit-actions">Actions</h2>
          <div className={styles.row}>
            <Button variant="primary">Re-score order</Button>
            <Button>Edit draft</Button>
            <Button variant="ghost">
              Open dossier <ArrowRight size={16} aria-hidden="true" />
            </Button>
            <Button disabled>Disabled</Button>
          </div>
        </section>
      </div>
    </>
  );
}
