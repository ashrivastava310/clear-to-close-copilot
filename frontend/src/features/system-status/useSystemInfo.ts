import { useQuery } from "@tanstack/react-query";

import { fetchSystemInfo } from "./api";

export const systemInfoQueryKey = ["system", "info"] as const;

export function useSystemInfo() {
  return useQuery({
    queryKey: systemInfoQueryKey,
    queryFn: ({ signal }) => fetchSystemInfo(signal),
  });
}
