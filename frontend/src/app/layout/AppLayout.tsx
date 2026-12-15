import { Sparkles } from "lucide-react";
import { useCallback, useState } from "react";
import { NavLink, Outlet } from "react-router-dom";

import { CommandPalette, useCommandPaletteShortcut } from "@/features/command-palette";

import { HouseLineArt, Logo } from "@/shared/ui";

import { BandSlotProvider } from "./bandSlot";
import { useBandSlot } from "./bandSlotContext";
import styles from "./AppLayout.module.css";
import { PaletteToggle } from "./PaletteToggle";
import { ThemeToggle } from "./ThemeToggle";

const NAV = [
  { to: "/", label: "Approach", end: true },
  { to: "/orders", label: "Orders", end: false },
  { to: "/insights", label: "Insights", end: false },
  { to: "/kit", label: "Design kit", end: false },
];

function Header({ onAsk }: { onAsk: () => void }) {
  return (
    <header className={styles.header}>
      <div className={`page ${styles.headerInner}`}>
        <NavLink to="/" className={styles.brand} aria-label="Clear to Close, home">
          <Logo />
          Clear to Close
        </NavLink>
        <nav aria-label="Main" className={styles.nav}>
          {NAV.map((item) => (
            <NavLink key={item.to} to={item.to} end={item.end} className={styles.navLink}>
              {item.label}
            </NavLink>
          ))}
        </nav>
        <span className={styles.spacer} />
        <button
          type="button"
          className={styles.ask}
          aria-keyshortcuts="Control+K Meta+K"
          onClick={onAsk}
        >
          <Sparkles size={16} color="var(--chrome-muted)" aria-hidden="true" />
          <span className={styles.askLong}>Ask the Copilot or find an order</span>
          <span className={styles.askShort}>Ask or find</span>
          <span className={styles.kbd} aria-hidden="true">
            Ctrl K
          </span>
        </button>
        <span className={styles.stamp}>SYNTHETIC DATA</span>
        <PaletteToggle />
        <ThemeToggle />
        <span className={styles.avatar} aria-label="Signed in as Dana Ortiz">
          DO
        </span>
      </div>
    </header>
  );
}

function Band({ onAsk }: { onAsk: () => void }) {
  const { content } = useBandSlot();
  return (
    <div className={styles.band}>
      <HouseLineArt className={styles.art} />
      <Header onAsk={onAsk} />
      {content}
    </div>
  );
}

/** Navy brand band (header + the page's briefing) above the routed page. */
export function AppLayout() {
  const [paletteOpen, setPaletteOpen] = useState(false);
  const togglePalette = useCallback(() => {
    setPaletteOpen((open) => !open);
  }, []);
  const openPalette = useCallback(() => {
    setPaletteOpen(true);
  }, []);
  useCommandPaletteShortcut(togglePalette, openPalette);

  return (
    <BandSlotProvider>
      <Band onAsk={openPalette} />
      <CommandPalette open={paletteOpen} onOpenChange={setPaletteOpen} />
      <main>
        <Outlet />
      </main>
    </BandSlotProvider>
  );
}
