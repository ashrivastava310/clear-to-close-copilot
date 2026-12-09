# Security practices

The PoC handles only synthetic data, but it is built with production habits so they carry over.

## Secrets

- Secrets (API keys, LLM keys) live only in environment variables or a local `.env` file.
- `.env` is git-ignored; `.env.example` lists every variable with a placeholder value.
- Settings load secrets as `SecretStr`, so they never appear in logs, reprs or error messages.
- The logging redaction filter masks values of keys named like `key`, `token`, `secret`,
  `password` or `authorization`.
- Never commit secrets. If one leaks, rotate it immediately and tell the team.

## Database access

- SQL Server LocalDB with **Windows Authentication only** (ADR-0009): no database user or password
  exists, so none can leak.
- Connection settings are read from `.env`; code contains no server names or credentials.
- `TrustServerCertificate=yes` is used only because LocalDB is local and self-signed. A shared
  server must present a trusted certificate and set `CTC_SQLSERVER_TRUST_SERVER_CERTIFICATE=false`.
- The project creates and uses only its own database, `ClearToCloseCopilot`.

## Authentication and authorisation

- Business endpoints require an `X-API-Key` header (ADR-0006), compared with
  `secrets.compare_digest` to prevent timing attacks.
- Health endpoints are public and reveal no internal details.
- The frontend reads `VITE_API_KEY` at build time, so the key is visible in the browser bundle.
  This is acceptable only for the local PoC; production replaces it with SSO.
- In production this is replaced by the client's identity provider (OAuth 2.0 / OIDC) with
  role-based access; the router code does not change.

## Input handling

- Every request body and query parameter is validated by a pydantic schema with explicit
  types, lengths and ranges.
- File uploads: PDF only (checked by content signature, not just extension), maximum size
  from settings (default 10 MB), stored under a generated name, SHA-256 recorded.
- No SQL is built from strings; SQLAlchemy parameterises every query.

## HTTP

- CORS allows only the origins listed in `CTC_CORS_ORIGINS`.
- Security headers on every response: `X-Content-Type-Options: nosniff`,
  `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, a restrictive
  `Content-Security-Policy` for API responses.
- Error responses never contain stack traces, SQL or file paths; they carry a request ID that
  links to the server log.
- Interactive API docs (`/docs`) are disabled when `CTC_ENVIRONMENT=production`.

## LLM safety

- Text extracted from documents is treated as untrusted data. Prompts clearly separate
  instructions from document content, and the model's output is validated against a schema.
- The Copilot can act only through defined tools that call our own use cases; it has no
  direct database or file-system access.
- Drafted messages are never sent automatically.
- Only synthetic data is ever sent to the LLM provider.

## Dependencies

- Versions are pinned to compatible ranges in `pyproject.toml` and `package.json`.
- Run `pip-audit` (backend) and `npm audit` (frontend) before each release.

## Reporting

Report suspected security issues privately to the project lead, not in public issues.
