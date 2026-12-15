import { useState } from "react";

import { applyPalette, currentPalette, type Palette, PALETTE_LABEL } from "@/shared/lib/theme";

import styles from "./AppLayout.module.css";

/** Switches between the Liquid Depth colours and the original Mortgage Connect colours. */
export function PaletteToggle() {
  const [palette, setPalette] = useState<Palette>(currentPalette);
  const next: Palette = palette === "mc" ? "depth" : "mc";
  return (
    <button
      type="button"
      className={styles.iconButton}
      aria-label={`Colour theme: ${PALETTE_LABEL[palette]}. Switch to ${PALETTE_LABEL[next]}`}
      title={`Colours: ${PALETTE_LABEL[palette]} (click for ${PALETTE_LABEL[next]})`}
      onClick={() => {
        applyPalette(next);
        setPalette(next);
      }}
    >
      <span className={styles.swatch} data-palette={palette} aria-hidden="true" />
    </button>
  );
}
