import type { Briefing } from "@/shared/api/riskTypes";
import { numberWord } from "@/shared/lib/format";
import { CAUSE_LABEL } from "@/shared/lib/risk";

export interface HeadlineParts {
  lead: string;
  rest: string;
  causeSentence: string | null;
}

/** "Ten closings are drifting. Five of them are stuck on title." — from live numbers. */
export function buildHeadline(b: Briefing): HeadlineParts {
  if (b.high === 0) {
    return { lead: "No closings", rest: " are at high risk today.", causeSentence: null };
  }
  const lead = `${numberWord(b.high)} closing${b.high === 1 ? "" : "s"}`;
  const rest = b.high === 1 ? " is drifting." : " are drifting.";
  const cause = b.top_cause ? CAUSE_LABEL[b.top_cause].toLowerCase() : null;
  let causeSentence: string | null = null;
  if (cause && b.top_cause_high_count > 0) {
    if (b.high === 1) causeSentence = `It is stuck on ${cause}.`;
    else if (b.top_cause_high_count === b.high)
      causeSentence = `All of them are stuck on ${cause}.`;
    else {
      const verb = b.top_cause_high_count === 1 ? "is" : "are";
      causeSentence = `${numberWord(b.top_cause_high_count)} of them ${verb} stuck on ${cause}.`;
    }
  }
  return { lead, rest, causeSentence };
}
