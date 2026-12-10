import { useEffect } from "react";

const OPEN_EVENT = "ctc:open-command-palette";

/** Opens the palette from anywhere in the app (e.g. an "Ask the Copilot" tile). */
export function openCommandPalette(): void {
  window.dispatchEvent(new Event(OPEN_EVENT));
}

/** Toggles on Ctrl+K / Cmd+K anywhere in the app, and opens on openCommandPalette(). */
export function useCommandPaletteShortcut(toggle: () => void, open: () => void) {
  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key.toLowerCase() === "k" && (event.ctrlKey || event.metaKey)) {
        event.preventDefault();
        toggle();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    window.addEventListener(OPEN_EVENT, open);
    return () => {
      window.removeEventListener("keydown", onKeyDown);
      window.removeEventListener(OPEN_EVENT, open);
    };
  }, [toggle, open]);
}
