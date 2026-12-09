import { Link } from "react-router-dom";

import { BandContent } from "@/app/layout/bandSlot";
import { Briefing } from "@/app/layout/Briefing";
import { SystemStatusCard } from "@/features/system-status";
import { buttonClass } from "@/shared/ui";

/** Placeholder until the scoring API lands (phase 3): shows the band and backend status. */
export function ApproachPage() {
  return (
    <>
      <BandContent>
        <Briefing
          overline="Approach · foundation build"
          headline={
            <>
              The design is in place. <em>Risk scores</em> arrive with the model.
            </>
          }
          figures={[
            { value: "5,050", label: "synthetic orders generated" },
            { value: "26%", label: "historical delay rate" },
          ]}
          action={
            <Link to="/kit" className={buttonClass} data-variant="onBrand">
              Open the design kit
            </Link>
          }
        />
      </BandContent>
      <div className="page" style={{ paddingTop: 48, paddingBottom: 80 }}>
        <SystemStatusCard />
      </div>
    </>
  );
}
