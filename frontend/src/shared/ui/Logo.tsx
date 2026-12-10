/** Product mark: a house with a check. Our own mark — no client logo (DATA_POLICY.md). */
export function Logo({ size = 28 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 28 28" fill="none" aria-hidden="true">
      <rect width="28" height="28" rx="7" fill="#fff" />
      <path
        d="M7 14.5 14 8.5 21 14.5V20.5H7Z"
        stroke="var(--brand-mark)"
        strokeWidth="1.8"
        strokeLinejoin="round"
      />
      <path
        d="m11.5 16.5 2 2 3.5-4"
        stroke="var(--brand-mark)"
        strokeWidth="1.8"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}
