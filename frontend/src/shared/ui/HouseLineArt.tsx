/** Faint rooftop line art for the brand band. Decorative only. */
export function HouseLineArt({ className }: { className?: string }) {
  return (
    <svg
      className={className}
      width="560"
      height="300"
      viewBox="0 0 560 300"
      fill="none"
      stroke="var(--on-brand-accent)"
      strokeWidth="1.4"
      aria-hidden="true"
    >
      <path d="M40 230V150l80-60 80 60v80" />
      <path d="M75 230v-50h30v50" />
      <rect x="140" y="165" width="34" height="28" />
      <path d="M230 230V120l100-70 100 70v110" />
      <path d="M300 230v-55h60v55" />
      <rect x="250" y="140" width="36" height="30" />
      <rect x="380" y="140" width="36" height="30" />
      <path d="M380 70V40h20v45" />
      <path d="M460 230v-60l50-35 50 35" />
      <path d="M0 230h560" strokeDasharray="3 6" />
    </svg>
  );
}
