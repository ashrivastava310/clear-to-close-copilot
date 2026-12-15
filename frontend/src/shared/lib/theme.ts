/** Light / midnight theme (ADR-0011). The choice is remembered per browser. */
export type Theme = "light" | "dark";

const KEY = "ctc-theme";

export function currentTheme(): Theme {
  return document.documentElement.dataset.theme === "dark" ? "dark" : "light";
}

export function applyTheme(theme: Theme): void {
  document.documentElement.dataset.theme = theme;
  try {
    localStorage.setItem(KEY, theme);
  } catch {
    // Storage can be unavailable (private mode); the theme still applies for this visit.
  }
}

/**
 * Colour palette, independent of light / midnight: "depth" is the Liquid Depth indigo (ADR-0013,
 * the default) and "mc" the original Mortgage Connect maroon band (ADR-0011). Remembered per browser.
 */
export type Palette = "depth" | "mc";

const PALETTE_KEY = "ctc-palette";

export const PALETTE_LABEL: Record<Palette, string> = {
  depth: "Liquid Depth",
  mc: "Mortgage Connect",
};

export function currentPalette(): Palette {
  return document.documentElement.dataset.palette === "mc" ? "mc" : "depth";
}

export function applyPalette(palette: Palette): void {
  document.documentElement.dataset.palette = palette;
  try {
    localStorage.setItem(PALETTE_KEY, palette);
  } catch {
    // Storage can be unavailable (private mode); the palette still applies for this visit.
  }
}
