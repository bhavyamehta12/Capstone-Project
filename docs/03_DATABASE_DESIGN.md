# AssetDesk · Database design

**Proposal** · PostgreSQL holds authoritative state for DEV, QA and PROD. Use separate databases and credentials. SQLAlchemy maps the schema through Psycopg. Alembic owns schema revisions.

## Entity relationships

```mermaid
erDiagram
    users ||--o{ sessions : owns
    users ||--o{ asset_assignments : receives
    users ||--o{ asset_assignments : issues
    users o|--o{ asset_assignments : accepts_return
    assets ||--o{ asset_assignments : tracks
    users ||--o{ tickets : reports
    users o|--o{ tickets : handles
    assets o|--o{ tickets : concerns
    tickets ||--|{ ticket_history : records
    users ||--o{ ticket_history : authors
    users o|--o{ activity_logs : performs
    users {
        uuid id PK
        text employee_code UK
        text email UK
        text role
        boolean active
    }
    sessions {
        uuid id PK
        uuid user_id FK
        text token_digest UK
        timestamptz expires_at
    }
    assets {
        uuid id PK
        text tag UK
        text serial_number UK
        text asset_type
        text condition
    }
    asset_assignments {
        uuid id PK
        uuid asset_id FK
        uuid employee_id FK
        uuid assigned_by FK
        uuid returned_by FK
        timestamptz assigned_at
        timestamptz returned_at
    }
    tickets {
        uuid id PK
        text code UK
        uuid created_by FK
        uuid assigned_to FK
        uuid asset_id FK
        text status
        text priority
        int target_minutes
    }
    ticket_history {
        uuid id PK
        uuid ticket_id FK
        uuid actor_id FK
        text event_type
        timestamptz occurred_at
    }
    activity_logs {
        uuid id PK
        uuid actor_id FK
        text action
        text entity_type
        uuid entity_id
        timestamptz occurred_at
    }
```

## Schema contract

Every table uses a UUID primary key. API path IDs use these keys. Human-readable employee codes, tags and ticket codes are stable unique display identifiers. Timestamps use `timestamptz` and UTC. Columns are required unless explicitly optional. Use restrictive foreign keys to preserve history.

| Table | Stored values and constraints |
|---|---|
| `users` | Unique normalized email and employee code, display name, password hash, role checked against ADMIN/SUPPORT/EMPLOYEE, active flag, time zone, created/updated times and version. Trim names and reject empty values. |
| `sessions` | User FK, unique opaque token digest, created, last seen and absolute expiry times, optional revocation time. Require expiry after creation. Store no raw session token. |
| `assets` | Unique normalized tag and serial, type checked against the five classes, brand, model, purchase date, condition, created/updated times and version. Condition is SERVICEABLE, UNDER_REPAIR, LOST or RETIRED. |
| `asset_assignments` | Asset and employee FKs, assigning admin and start time, optional paired return actor and end time, optional return reason. End cannot precede start. A null end means active custody. |
| `tickets` | Unique sequence-backed code, title, description, category, priority, created time, creator FK, optional support and asset FKs, status, positive target minutes, classification rule version, updated time and version. Resolution text, resolved time and closed time are conditional. |
| `ticket_history` | Ticket and actor FKs, event type, occurrence time, sequence within ticket, optional previous/new state, reason and comment text. Require text on comment events. Unique ticket plus sequence. Append-only. |
| `activity_logs` | Optional actor FK for anonymous/system events, action, outcome, request ID, occurrence time, optional entity type and ID pair, allowlisted metadata. Append-only. The generic target is an audit reference with no cascading FK. |

**Normalization.** User details live once. Assignment intervals implement the many-to-many relationship over time. An open assignment on a serviceable asset yields ASSIGNED. Otherwise a serviceable asset is AVAILABLE. Other conditions map directly to their public status. Do not duplicate current holder on assets. A historical ticket can retain its original asset after a return without revealing the next holder.

Ticket category, priority and state use named CHECK constraints for the [allowed values](01_REQUIREMENTS.md). OPEN has no assignee and every later state requires one. Only RESOLVED and CLOSED carry a nonblank resolution and resolved time. Only CLOSED carries a closed time. Require creation ≤ resolution ≤ closure when applicable. Persist the agreed SLA duration as a policy snapshot. Derive deadlines, countdowns, breach status, durations and averages at query or response time.

## Queries and indexes

| Access pattern | Index or guard |
|---|---|
| Login and session validation | Unique normalized email and token digest, sessions by user and expiry |
| Inventory identity and browsing | Unique tag and serial, asset type plus condition, stable ID tie-breaker |
| Current custody | Partial unique index on asset ID where returned time is null, partial employee index for active rows |
| Custody timeline | Asset ID and descending assigned time |
| Personal tickets and support queue | Creator plus created time, assignee plus status and created time |
| Admin SLA and routing | Status, priority and created time. Revision `008_query_performance.py` adds composite indexes for these scopes and for active custody, asset requests and audit actors. Bound date ranges and confirm plans against representative data. |
| History and audit | Ticket and sequence, actor and occurred time, entity type and ID and occurred time |

## Transaction policy and ACID

1. **Atomicity.** Create ticket, first event and audit in one transaction. The same rule covers priority changes, transfer, return, resolution and closure. Roll back the entire command on a required write failure.
2. **Consistency.** Validate roles, eligibility, former assignment and transition policy in the service under lock. PostgreSQL enforces unique, foreign key, CHECK and NOT NULL rules. Block custody of unserviceable assets. Require active support for routing.
3. **Isolation.** Use READ COMMITTED with row locks for transitions. Lock affected user rows in stable ID order, then the asset or ticket. Recheck versions and actor scope after locking. Serialize admin membership changes with a shared transaction lock. Concurrent assignments have one winner. Return 409 for stale versions or conflicting custody. Multi-query report snapshots use a short read-only repeatable-read transaction when needed.
4. **Durability.** Commit before publishing. Mount PostgreSQL storage on a named volume. Verify restart persistence, backup and a restore into an isolated database.

For reassignment, lock and validate the current row, close the previous interval, flush, insert the next interval at the same timestamp and audit together. Never expose intermediate availability. On deactivation, reject unresolved responsibility conflicts, preserve old foreign keys and revoke sessions. Never delete history through a resource DELETE.

## Migration plan

Start with users, sessions and audit. Add assets and assignments next, followed by tickets and history together. Use reviewed, ordered revisions with named constraints. Backfill before tightening existing columns. Test upgrade on empty and populated QA schemas, rehearse reversible downgrades on disposable copies and document restore procedures for destructive changes. Never run test resets against DEV or PROD.
