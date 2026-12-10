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

## AI features and LLM safety (ADR-0010)

- The default engine is offline (rules, no network). An LLM provider is used only when
  `CTC_LLM_PROVIDER` and `CTC_LLM_API_KEY` are set in `.env`; any provider failure falls back to
  the offline engine.
- Text from documents and questions is untrusted: it is fenced in `<document>`/`<question>`
  tags and the model is told never to follow instructions inside it. Replies must be JSON and
  are validated against strict schemas before use.
- Answers may cite only orders that exist; anything else is dropped by the use case.
- The Copilot has no tools, database or file-system access: it only sees the rows it is given.
- Prompts and replies are never logged. Drafted emails are never sent by the system.
- Only synthetic data is ever sent to an LLM provider.
- The local provider (ADR-0012) talks only to a model server on this machine: loopback
  addresses are enforced in settings and in the adapter, and environment proxies are ignored.
- The risk explanation only puts the model's own score and drivers into words; a reply that
  quotes a percentage not in the facts is rejected and the offline engine answers.

## Uploads

- `.txt` (UTF-8) and text-based `.pdf` only; size limit `CTC_MAX_UPLOAD_BYTES` (10 MB default).
- PDF magic bytes are checked; encrypted or over-40-page PDFs are refused.
- Files are stored under random names in `uploads/` (git-ignored). The caller's file name is
  reduced to its base name and kept only as metadata. Every reading is audit-logged.

## Dependencies

- Versions are pinned to compatible ranges in `pyproject.toml` and `package.json`.
- Run `pip-audit` (backend) and `npm audit` (frontend) before each release.

## Reporting

Report suspected security issues privately to the project lead, not in public issues.
