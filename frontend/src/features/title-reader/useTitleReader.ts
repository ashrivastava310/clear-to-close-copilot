import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef } from "react";

import { fetchSampleCommitment, uploadCommitment } from "@/shared/api/assistant";
import { riskKeys } from "@/shared/api/risk";

/** Upload a commitment (or the synthetic sample) and refresh everything that shows risk. */
export function useReadCommitment(orderNumber: string) {
  const client = useQueryClient();
  // Leaving the order page cancels a read that is still waiting on the AI model.
  const inFlight = useRef<AbortController | null>(null);
  useEffect(
    () => () => {
      inFlight.current?.abort();
    },
    [],
  );
  return useMutation({
    mutationFn: async (file: File | "sample") => {
      inFlight.current?.abort();
      const controller = new AbortController();
      inFlight.current = controller;
      const upload =
        file === "sample"
          ? new File([await fetchSampleCommitment(orderNumber)], `${orderNumber}-sample.txt`, {
              type: "text/plain",
            })
          : file;
      return uploadCommitment(orderNumber, upload, controller.signal);
    },
    onSuccess: async () => {
      await Promise.all([
        client.invalidateQueries({ queryKey: riskKeys.dossier(orderNumber) }),
        client.invalidateQueries({ queryKey: riskKeys.briefing }),
        client.invalidateQueries({ queryKey: ["queue"] }),
      ]);
    },
  });
}

/** Saves the synthetic sample commitment as a .txt file. */
export async function downloadSample(orderNumber: string) {
  const text = await fetchSampleCommitment(orderNumber);
  const url = URL.createObjectURL(new Blob([text], { type: "text/plain" }));
  const link = document.createElement("a");
  link.href = url;
  link.download = `${orderNumber}-sample-commitment.txt`;
  link.click();
  URL.revokeObjectURL(url);
}
