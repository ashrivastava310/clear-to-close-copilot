/**
 * The greeting line on Approach: "Good afternoon, Dana · Tue, Dec 15 · scored 2:00 PM".
 *
 * The backend runs on the real clock by default and the demo data is rebuilt around today
 * (scripts\demo-reset.cmd). When a fixed clock is configured instead (CTC_DEMO_AS_OF), its date
 * is shown as a demo snapshot. All times are the viewer's local time.
 */

export interface BriefingLine {
  greeting: string;
  /** "Tue, Dec 15", or "Fri, Dec 11 (demo snapshot)" with a fixed clock. */
  day: string;
  /** "2:00 PM" today, or "Mon, Dec 14, 2:00 PM" on another day. */
  scored: string | null;
  /** Set when live data was built on an earlier day: the date it was built. */
  staleSince: string | null;
}

/** More than this apart from the real time, the backend's clock is a fixed snapshot. */
const FROZEN_AFTER_MS = 2 * 60 * 60 * 1000;

export function greetingFor(hour: number): string {
  if (hour >= 5 && hour < 12) return "Good morning";
  if (hour >= 12 && hour < 17) return "Good afternoon";
  return "Good evening";
}

export function briefingLine(
  asOf: string,
  scoredAt: string | null,
  now: Date = new Date(),
  timeZone?: string,
): BriefingLine {
  const tz = timeZone ? { timeZone } : {};
  const dayOf = (d: Date) =>
    d.toLocaleDateString("en-US", { weekday: "short", month: "short", day: "numeric", ...tz });
  const timeOf = (d: Date) =>
    d.toLocaleTimeString("en-US", { hour: "numeric", minute: "2-digit", ...tz });
  const hour = Number(now.toLocaleString("en-US", { hour: "numeric", hourCycle: "h23", ...tz }));

  const clock = new Date(asOf);
  const frozen = Math.abs(clock.getTime() - now.getTime()) > FROZEN_AFTER_MS;
  const today = dayOf(now);

  let scored: string | null = null;
  let staleSince: string | null = null;
  if (scoredAt) {
    const at = new Date(scoredAt);
    const sameDay = dayOf(at) === (frozen ? dayOf(clock) : today);
    scored = sameDay ? timeOf(at) : `${dayOf(at)}, ${timeOf(at)}`;
    if (!frozen && dayOf(at) !== today) staleSince = dayOf(at);
  }

  return {
    greeting: greetingFor(hour),
    day: frozen ? `${dayOf(clock)} (demo snapshot)` : today,
    scored,
    staleSince,
  };
}
