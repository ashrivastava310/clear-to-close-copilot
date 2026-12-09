import {
  Building2,
  CircleCheck,
  ClipboardCheck,
  FileText,
  House,
  type LucideIcon,
} from "lucide-react";

import { CAUSE_LABEL, type DelayCause } from "@/shared/lib/risk";

import styles from "./ui.module.css";

const ICON: Record<DelayCause | "NONE", LucideIcon> = {
  TITLE: House,
  CONDITIONS: ClipboardCheck,
  TAXES: Building2,
  DOCUMENTS: FileText,
  NONE: CircleCheck,
};

/** Icon + label for the likely delay cause. */
export function CauseTag({ cause }: { cause: DelayCause | "NONE" }) {
  const Icon = ICON[cause];
  return (
    <span className={styles.cause} data-cause={cause}>
      <Icon size={16} strokeWidth={1.8} aria-hidden="true" />
      {CAUSE_LABEL[cause]}
    </span>
  );
}
