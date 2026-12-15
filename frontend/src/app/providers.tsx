import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MotionConfig } from "motion/react";
import type { ReactNode } from "react";

import { ApiError } from "@/shared/api/apiError";

const queryClient = new QueryClient({
  defaultOptions: {
    // "always": send the request even when the browser says it is offline, so it fails at once
    // with "Cannot reach the server" instead of waiting silently (a draft would spin forever).
    queries: {
      networkMode: "always",
      staleTime: 30_000,
      refetchOnWindowFocus: false,
      // Retry only transient failures, at most twice.
      retry: (failureCount, error) =>
        error instanceof ApiError && error.isRetryable && failureCount < 2,
    },
    mutations: { networkMode: "always" },
  },
});

export function AppProviders({ children }: { children: ReactNode }) {
  return (
    <QueryClientProvider client={queryClient}>
      <MotionConfig reducedMotion="user">{children}</MotionConfig>
    </QueryClientProvider>
  );
}
