import { Moon, Sun } from "lucide-react";
import { useState } from "react";

import { applyTheme, currentTheme, type Theme } from "@/shared/lib/theme";

import styles from "./AppLayout.module.css";

/** Switches between the light and midnight themes. */
export function ThemeToggle() {
  const [theme, setTheme] = useState<Theme>(currentTheme);
  const next: Theme = theme === "dark" ? "light" : "dark";
  return (
    <button
      type="button"
      className={styles.iconButton}
      aria-label={`Switch to ${next === "dark" ? "dark" : "light"} theme`}
      title={`Switch to ${next} theme`}
      onClick={() => {
        applyTheme(next);
        setTheme(next);
      }}
    >
      {theme === "dark" ? (
        <Sun size={16} aria-hidden="true" />
      ) : (
        <Moon size={16} aria-hidden="true" />
      )}
    </button>
  );
}
