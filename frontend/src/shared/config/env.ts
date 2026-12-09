/**
 * Typed, validated access to build-time environment variables.
 * Fails fast with a clear message instead of sending requests to "undefined".
 */

function required(name: keyof ImportMetaEnv, value: string | undefined): string {
  if (!value || value.trim() === "") {
    throw new Error(`Missing ${name}. Add it to the repository root .env file (see .env.example).`);
  }
  return value.trim();
}

export const env = {
  apiBaseUrl: required("VITE_API_BASE_URL", import.meta.env.VITE_API_BASE_URL).replace(/\/+$/, ""),
  // Local PoC only: a key in a browser bundle is visible to users. Production uses SSO (ADR-0006).
  apiKey: required("VITE_API_KEY", import.meta.env.VITE_API_KEY),
} as const;
