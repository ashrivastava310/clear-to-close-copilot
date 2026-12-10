import type { Factor } from "@/shared/api/riskTypes";

export interface LedgerRow extends Factor {
  start: number; // cumulative risk (0..100) before this factor
  end: number; // cumulative risk after this factor
}

/** Running totals so each factor can be drawn as a step from the starting point to the score. */
export function ledgerRows(baseRate: number, factors: Factor[]): LedgerRow[] {
  let running = baseRate * 100;
  return factors.map((f) => {
    const start = running;
    running += f.points;
    return { ...f, start, end: running };
  });
}

/** A switch is offered only where resolving the issue would remove risk. */
export const canResolve = (f: Factor): boolean => f.resolution !== null && f.points > 0;
