import { useEffect, useMemo, useState, type ReactNode } from "react";

import { BandSlotContext, useBandSlot } from "./bandSlotContext";

/** Lets each page place its briefing inside the shared crimson band. */
export function BandSlotProvider({ children }: { children: ReactNode }) {
  const [content, setContent] = useState<ReactNode>(null);
  const value = useMemo(() => ({ content, setContent }), [content]);
  return <BandSlotContext.Provider value={value}>{children}</BandSlotContext.Provider>;
}

/** Render children inside the brand band for as long as the calling page is mounted. */
export function BandContent({ children }: { children: ReactNode }) {
  const { setContent } = useBandSlot();
  useEffect(() => {
    setContent(children);
    return () => {
      setContent(null);
    };
  }, [children, setContent]);
  return null;
}
