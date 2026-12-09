import { describe, expect, it } from "vitest";

import { ApiError, networkError, toApiError } from "./apiError";

describe("toApiError", () => {
  it("maps a problem+json body", () => {
    const error = toApiError(404, {
      title: "Not Found",
      status: 404,
      detail: "Order 9 was not found.",
      code: "ORDER_NOT_FOUND",
      request_id: "abc",
    });
    expect(error).toBeInstanceOf(ApiError);
    expect(error.code).toBe("ORDER_NOT_FOUND");
    expect(error.requestId).toBe("abc");
    expect(error.isRetryable).toBe(false);
  });

  it("wraps an unexpected body", () => {
    const error = toApiError(502, "<html>bad gateway</html>", "req-1");
    expect(error.code).toBe("UNEXPECTED_RESPONSE");
    expect(error.status).toBe(502);
    expect(error.requestId).toBe("req-1");
    expect(error.isRetryable).toBe(true);
  });

  it("treats network failures as retryable", () => {
    expect(networkError().isRetryable).toBe(true);
  });
});
