/**
 * The only module that talks HTTP. Components and features call these helpers, never fetch().
 * Adds the API key and a request ID, parses JSON and turns every failure into ApiError.
 */
import { env } from "@/shared/config/env";

import { networkError, toApiError } from "./apiError";

type Method = "GET" | "POST" | "PUT" | "PATCH" | "DELETE";

interface RequestOptions {
  body?: unknown;
  signal?: AbortSignal;
  /** "text" returns the raw body (e.g. a .txt download) instead of parsing JSON. */
  as?: "json" | "text";
}

const newRequestId = (): string => crypto.randomUUID().replace(/-/g, "");

async function request<T>(method: Method, path: string, options: RequestOptions = {}): Promise<T> {
  const requestId = newRequestId();
  const headers: Record<string, string> = {
    Accept: options.as === "text" ? "text/plain" : "application/json",
    "X-API-Key": env.apiKey,
    "X-Request-ID": requestId,
  };
  const isForm = options.body instanceof FormData;
  if (options.body !== undefined && !isForm) {
    headers["Content-Type"] = "application/json";
  }

  let response: Response;
  try {
    response = await fetch(`${env.apiBaseUrl}${path}`, {
      method,
      headers,
      ...(options.body !== undefined
        ? { body: isForm ? (options.body as FormData) : JSON.stringify(options.body) }
        : {}),
      ...(options.signal ? { signal: options.signal } : {}),
    });
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") throw error;
    throw networkError();
  }

  const text = await response.text();
  if (response.ok && options.as === "text") return text as T;
  let body: unknown;
  try {
    body = text ? JSON.parse(text) : undefined;
  } catch {
    body = undefined;
  }
  if (!response.ok) {
    throw toApiError(response.status, body, response.headers.get("X-Request-ID") ?? requestId);
  }
  return body as T;
}

export const http = {
  get: <T>(path: string, signal?: AbortSignal) => request<T>("GET", path, signal ? { signal } : {}),
  getText: (path: string, signal?: AbortSignal) =>
    request<string>("GET", path, signal ? { signal, as: "text" } : { as: "text" }),
  post: <T>(path: string, body?: unknown) => request<T>("POST", path, { body }),
  put: <T>(path: string, body?: unknown) => request<T>("PUT", path, { body }),
  patch: <T>(path: string, body?: unknown) => request<T>("PATCH", path, { body }),
  delete: <T>(path: string) => request<T>("DELETE", path),
};
