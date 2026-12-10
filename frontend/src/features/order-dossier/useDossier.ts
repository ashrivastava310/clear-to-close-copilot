import { useMutation, useQuery } from "@tanstack/react-query";

import { fetchDossier, postWhatIf, riskKeys } from "@/shared/api/risk";
import type { ResolutionKey } from "@/shared/api/riskTypes";

export function useDossier(orderNumber: string) {
  return useQuery({
    queryKey: riskKeys.dossier(orderNumber),
    queryFn: ({ signal }) => fetchDossier(orderNumber, signal),
  });
}

export function useWhatIf(orderNumber: string) {
  return useMutation({
    mutationFn: (resolve: ResolutionKey[]) => postWhatIf(orderNumber, resolve),
  });
}
