/** RFC 7807 problem details returned by the backend for every error. */
export interface ProblemDetail {
  type?: string;
  title: string;
  status: number;
  detail: string;
  code: string;
  request_id?: string;
  errors?: { field: string; message: string }[];
}

/** The single error type thrown by the HTTP client. */
export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly requestId: string | undefined;
  readonly fieldErrors: { field: string; message: string }[];

  constructor(problem: ProblemDetail) {
    super(problem.detail);
    this.name = "ApiError";
    this.status = problem.status;
    this.code = problem.code;
    this.requestId = problem.request_id;
    this.fieldErrors = problem.errors ?? [];
  }

  /** True for errors worth retrying automatically (network or server availability). */
  get isRetryable(): boolean {
    return this.status === 0 || this.status === 502 || this.status === 503 || this.status === 504;
  }
}

function isProblemDetail(value: unknown): value is ProblemDetail {
  return (
    typeof value === "object" &&
    value !== null &&
    "status" in value &&
    "code" in value &&
    "detail" in value
  );
}

/** Convert any failed response body into an ApiError, even if it is not problem+json. */
export function toApiError(status: number, body: unknown, requestId?: string): ApiError {
  if (isProblemDetail(body)) {
    return new ApiError(body);
  }
  return new ApiError({
    title: "Request failed",
    status,
    detail: "The server returned an unexpected response.",
    code: "UNEXPECTED_RESPONSE",
    ...(requestId ? { request_id: requestId } : {}),
  });
}

export const timeoutError = (): ApiError =>
  new ApiError({
    title: "Timed out",
    status: 0,
    detail: "The server took too long to answer. Try again.",
    code: "TIMEOUT",
  });

export const networkError = (): ApiError =>
  new ApiError({
    title: "Network error",
    status: 0,
    detail: "Cannot reach the server. Check that the backend is running.",
    code: "NETWORK_ERROR",
  });
