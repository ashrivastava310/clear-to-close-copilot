/**
 * The only module that talks HTTP. Components and features call these helpers, never fetch().
 * Adds the API key and a request ID, parses JSON and turns every failure into ApiError.
 */
import { env } from "@/shared/config/env";

import { networkError, timeoutError, toApiError } from "./apiError";

type Method = "GET" | "POST" | "PUT" | "PATCH" | "DELETE";

interface RequestOptions {
  body?: unknown;
  signal?: AbortSignal;
  /** "text" returns the raw body (e.g. a .txt download) instead of parsing JSON. */
  as?: "json" | "text";
  /** Give up after this many milliseconds with a TIMEOUT ApiError, so nothing waits forever. */
  timeoutMs?: number;
}

export type PostOptions = Pick<RequestOptions, "signal" | "timeoutMs">;

/** 32 hex characters. crypto.randomUUID exists only on localhost or https, so it would break the
 *  app when teammates open it by network address (http://10.x.x.x); getRandomValues works everywhere. */
const newRequestId = (): string =>
  Array.from(crypto.getRandomValues(new Uint8Array(16)), (b) => b.toString(16).padStart(2, "0")).join("");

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

  // One controller for the caller's signal and the time limit.
  const controller = new AbortController();
  const outer = options.signal;
  const forward = () => {
    controller.abort();
  };
  if (outer?.aborted) controller.abort();
  outer?.addEventListener("abort", forward);
  const limit = { hit: false };
  const timer =
    options.timeoutMs === undefined
      ? undefined
      : setTimeout(() => {
          limit.hit = true;
          controller.abort();
        }, options.timeoutMs);

  let response: Response;
  let text: string;
  try {
    response = await fetch(`${env.apiBaseUrl}${path}`, {
      method,
      headers,
      ...(options.body !== undefined
        ? { body: isForm ? (options.body as FormData) : JSON.stringify(options.body) }
        : {}),
      signal: controller.signal,
    });
    text = await response.text();
  } catch (error) {
    if (limit.hit) throw timeoutError();
    if (error instanceof DOMException && error.name === "AbortError") throw error;
    throw networkError();
  } finally {
    clearTimeout(timer);
    outer?.removeEventListener("abort", forward);
  }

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
  post: <T>(path: string, body?: unknown, options: PostOptions = {}) =>
    request<T>("POST", path, { body, ...options }),
  put: <T>(path: string, body?: unknown) => request<T>("PUT", path, { body }),
  patch: <T>(path: string, body?: unknown) => request<T>("PATCH", path, { body }),
  delete: <T>(path: string) => request<T>("DELETE", path),
};
