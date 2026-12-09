import { ApiError } from "@/shared/api/apiError";

import styles from "./ErrorMessage.module.css";

interface ErrorMessageProps {
  error: unknown;
}

/** Consistent, user-safe rendering of any error, with the request ID for support. */
export function ErrorMessage({ error }: ErrorMessageProps) {
  const message = error instanceof Error ? error.message : "Something went wrong.";
  const requestId = error instanceof ApiError ? error.requestId : undefined;
  return (
    <div role="alert" className={styles.error}>
      <p>{message}</p>
      {requestId && <p className={styles.requestId}>Request ID: {requestId}</p>}
    </div>
  );
}
