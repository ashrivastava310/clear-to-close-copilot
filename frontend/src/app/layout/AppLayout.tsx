import { Sparkles } from "lucide-react";
import { NavLink, Outlet } from "react-router-dom";

import { HouseLineArt, Logo } from "@/shared/ui";

import { BandSlotProvider } from "./bandSlot";
import { useBandSlot } from "./bandSlotContext";
import styles from "./AppLayout.module.css";

const NAV = [
  { to: "/", label: "Approach", end: true },
  { to: "/orders", label: "Orders", end: false },
  { to: "/insights", label: "Insights", end: false },
  { to: "/kit", label: "Design kit", end: false },
];

function Header() {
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
        <button type="button" className={styles.ask} aria-keyshortcuts="Control+K Meta+K">
          <Sparkles size={16} color="var(--brand-rose)" aria-hidden="true" />
          Ask the Copilot or find an order
          <span className={styles.kbd}>Ctrl K</span>
        </button>
        <span className={styles.stamp}>SYNTHETIC DATA</span>
        <span className={styles.avatar} aria-label="Signed in as Dana Ortiz">
          DO
        </span>
      </div>
    </header>
  );
}

function Band() {
  const { content } = useBandSlot();
  return (
    <div className={styles.band}>
      <HouseLineArt className={styles.art} />
      <Header />
      {content}
    </div>
  );
}

/** Crimson brand band (header + the page's briefing) above the routed page. */
export function AppLayout() {
  return (
    <BandSlotProvider>
      <Band />
      <main>
        <Outlet />
      </main>
    </BandSlotProvider>
  );
}
