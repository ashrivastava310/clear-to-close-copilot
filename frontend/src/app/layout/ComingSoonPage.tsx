import { Link } from "react-router-dom";

import { buttonClass } from "@/shared/ui";

import { BandContent } from "./bandSlot";
import { Briefing } from "./Briefing";

/** Honest placeholder for screens scheduled in later phases. */
export function ComingSoonPage({ title }: { title: string }) {
  return (
    <BandContent>
      <Briefing
        overline={title}
        headline="This screen is planned for a later phase."
        action={
          <Link to="/" className={buttonClass} data-variant="onBrand">
            Back to Approach
          </Link>
        }
      />
    </BandContent>
  );
}
