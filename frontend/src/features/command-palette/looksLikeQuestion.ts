/** A question rather than a lookup: several words or a question mark. */
export const looksLikeQuestion = (query: string) =>
  query.trim().endsWith("?") || query.trim().split(/\s+/).length >= 3;
