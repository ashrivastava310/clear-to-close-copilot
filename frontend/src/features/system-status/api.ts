import { http } from "@/shared/api/httpClient";

export interface SystemInfo {
  name: string;
  version: string;
  environment: string;
  synthetic_data_only: boolean;
}

export const fetchSystemInfo = (signal?: AbortSignal) =>
  http.get<SystemInfo>("/api/v1/system/info", signal);
