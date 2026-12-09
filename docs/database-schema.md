# Database schema

The schema is normalised around one central table, `orders`. Every table is created and
changed only through Alembic migrations (`backend/migrations/`). The ORM definitions in
`backend/src/clear_to_close/infrastructure/persistence/models.py` are the source of truth;
this document explains them.

## Where the database lives

| Item | Value |
| --- | --- |
| Server | `(localdb)\MSSQLLocalDB` (SQL Server Express LocalDB on your laptop) |
| Database | `ClearToCloseCopilot` — created by this project, used by nothing else |
| Authentication | Windows Authentication only; no SQL login or password exists |
| Settings | `.env` (`CTC_DATABASE_BACKEND=sqlserver`, `CTC_SQLSERVER_HOST`, `CTC_SQLSERVER_DATABASE`, `CTC_SQLSERVER_DRIVER`) |
| One-time setup | `scripts\setup-sqlserver.cmd` (checks first, then creates the database) |

**Open it in SSMS:** Connect → Server name `(localdb)\MSSQLLocalDB` → Authentication *Windows
Authentication* → Connect → Databases → `ClearToCloseCopilot` → Tables. Right-click a table →
*Select Top 1000 Rows*. *Database Diagrams* → *New Database Diagram* shows the relationships.
`dbo.alembic_version` holds the current schema revision; do not edit it.

Make schema changes through migrations only, never by editing tables in SSMS: a change made in
SSMS is not in the code and is lost on the next rebuild.

## Conventions

| Rule | Detail |
| --- | --- |
| Names | `snake_case`, tables plural (`orders`), columns singular (`order_id`) |
| Primary keys | `id INTEGER` autoincrement; 1:1 child tables use `order_id` as PK and FK |
| Foreign keys | Always declared; `ON DELETE CASCADE` for children owned by an order, `NO ACTION` for reference data; at most one cascade path per table (SQL Server rule) |
| Enumerations | Stored as `VARCHAR` with a `CHECK` constraint listing allowed values (portable to PostgreSQL) |
| Money | `NUMERIC(12, 2)` |
| Timestamps | UTC, stored as `DATETIME2`; `created_at` / `updated_at` default to `SYSUTCDATETIME()` |
| Constraint names | Deterministic naming convention (`pk_`, `fk_`, `uq_`, `ck_`, `ix_`) so migrations are stable |
| Synthetic guard | `orders.is_synthetic` must be `TRUE` (CHECK constraint, ADR-0005) |

## Entity-relationship diagram

```mermaid
erDiagram
    states ||--o{ counties : contains
    counties ||--o{ orders : "located in"
    processors ||--o{ orders : "assigned to"
    orders ||--|| title_records : has
    orders ||--|| tax_records : has
    orders ||--o{ title_items : has
    orders ||--o{ lender_conditions : has
    orders ||--o{ order_documents : requires
    orders ||--o{ order_status_history : "moves through"
    orders ||--o{ document_uploads : receives
    orders ||--o{ risk_predictions : "scored by"
    model_versions ||--o{ risk_predictions : produces
    risk_predictions ||--o{ prediction_factors : "explained by"
    risk_predictions ||--o{ recommended_actions : suggests
    document_uploads ||--o{ title_items : "extracted into"
```

## Tables

### Reference data

| Table | Purpose | Key columns and constraints |
| --- | --- | --- |
| `states` | US states used by synthetic orders | `code CHAR(2)` PK, `name` unique |
| `counties` | Counties with recording backlog | `id` PK, `state_code` FK → states, `name`, `recording_backlog_days ≥ 0`; unique (`state_code`, `name`) |
| `processors` | Fictional processors / teams | `id` PK, `display_name`, `team`, `is_active` |

### Orders and their facts

| Table | Purpose | Key columns and constraints |
| --- | --- | --- |
| `orders` | One mortgage closing order | `id` PK, `order_number` unique, `property_address` (fictional), `county_id` FK, `processor_id` FK, `loan_type` ∈ {CONVENTIONAL, FHA, VA, USDA}, `loan_purpose` ∈ {PURCHASE, REFINANCE}, `loan_amount > 0`, `opened_at`, `scheduled_close_date`, `actual_close_date` (null while open), `reschedule_count ≥ 0`, `current_status`, `is_synthetic = TRUE` |
| `title_records` | 1:1 title summary | `order_id` PK/FK, `commitment_received_at`, `vesting_mismatch`, `estate_trust_poa`, `payoff_requested_at`, `payoff_received_at` |
| `title_items` | Requirements, exceptions, liens, judgments | `id` PK, `order_id` FK (cascade), `item_type` ∈ {REQUIREMENT, EXCEPTION, LIEN, JUDGMENT, TAX_LIEN}, `description`, `status` ∈ {OPEN, CLEARED}, `source` ∈ {GENERATED, EXTRACTED, MANUAL}, `document_upload_id` FK nullable (no action), `opened_at`, `cleared_at` |
| `tax_records` | 1:1 tax status | `order_id` PK/FK, `tax_cert_requested_at`, `tax_cert_received_at`, `delinquent_amount ≥ 0`, `taxes_due_before_close`, `next_due_date` |
| `lender_conditions` | Underwriting conditions | `id` PK, `order_id` FK, `condition_type`, `description`, `opened_at`, `cleared_at`; check `cleared_at ≥ opened_at` |
| `order_documents` | Documents required for closing | `id` PK, `order_id` FK, `doc_type` ∈ {PAYOFF, HOA_CERT, SURVEY, BORROWER_ID, INSURANCE, OTHER}, `requested_at`, `received_at`; unique (`order_id`, `doc_type`) |
| `order_status_history` | Every status change | `id` PK, `order_id` FK, `status`, `entered_at` |
| `document_uploads` | Files uploaded for an order | `id` PK, `order_id` FK, `doc_type`, `original_file_name`, `sha256` (64 chars), `size_bytes > 0`, `extraction_status` ∈ {PENDING, SUCCEEDED, FAILED}, `extracted_json`, `uploaded_at` |

### Predictions and actions

| Table | Purpose | Key columns and constraints |
| --- | --- | --- |
| `model_versions` | Trained model registry | `id` PK, `model_name`, `version`, `trained_at`, `metrics_json`, `artifact_path`, `is_active`; unique (`model_name`, `version`) |
| `risk_predictions` | One scoring of one order | `id` PK, `order_id` FK, `model_version_id` FK, `scored_at`, `delay_probability` between 0 and 1, `risk_tier` ∈ {LOW, MEDIUM, HIGH}, `predicted_cause` ∈ {TITLE, CONDITIONS, TAXES, DOCUMENTS}, `cause_confidence` between 0 and 1 |
| `prediction_factors` | Top SHAP contributors | `id` PK, `prediction_id` FK, `rank ≥ 1`, `feature_name`, `feature_value`, `contribution`, `description`; unique (`prediction_id`, `rank`) |
| `recommended_actions` | Suggested and drafted actions | `id` PK, `prediction_id` FK, `action_type`, `title`, `draft_text`, `status` ∈ {DRAFT, ACCEPTED, DISMISSED}, `created_at` |

### Audit

| Table | Purpose | Key columns |
| --- | --- | --- |
| `audit_log` | Who did what, when (uploads, scoring runs, Copilot questions) | `id` PK, `occurred_at`, `actor`, `action`, `entity_type`, `entity_id`, `request_id`, `details_json` |

## Indexes

| Index | Supports |
| --- | --- |
| `orders (scheduled_close_date)` | Risk queue sorted by days to close |
| `orders (current_status)` | Filtering open orders |
| `orders (county_id)`, `orders (processor_id)` | Joins and workload features |
| `title_items (order_id, status)` | Open title items per order |
| `lender_conditions (order_id, cleared_at)` | Open conditions per order |
| `order_status_history (order_id, entered_at)` | Timeline and time-in-status features |
| `risk_predictions (order_id, scored_at)` | Latest prediction per order |
| `risk_predictions (risk_tier)` | Queue filter by tier |
| `document_uploads (order_id)`, `document_uploads (sha256)` | Upload history, duplicate detection |
| `audit_log (occurred_at)`, `audit_log (entity_type, entity_id)` | Audit queries |

## Changing the schema

1. Edit `models.py`.
2. `alembic revision --autogenerate -m "short description"` (from `backend/`).
3. Review the generated script — autogenerate misses some changes (CHECK constraints, renames).
4. `alembic upgrade head`, run the tests, commit model and migration together.
5. Update this document.
