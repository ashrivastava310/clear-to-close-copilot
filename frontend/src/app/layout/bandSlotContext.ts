import { createContext, useContext, type ReactNode } from "react";

export interface BandSlot {
  content: ReactNode;
  setContent: (content: ReactNode) => void;
}

export const BandSlotContext = createContext<BandSlot | null>(null);

export function useBandSlot(): BandSlot {
  const slot = useContext(BandSlotContext);
  if (!slot) throw new Error("useBandSlot must be used inside BandSlotProvider");
  return slot;
}
