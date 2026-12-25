# AssetDesk · API design

**Contract proposal** · FastAPI paths below are relative to the backend root. The browser uses the same-origin `/api` proxy for REST. A = ADMIN, S = SUPPORT, E = EMPLOYEE. “Scoped” means all for A, assigned cases and relevant assets for S, own cases and current assets for E. [Authorization rules](06_SECURITY_DESIGN.md) apply before filtering, counting or returning data.

## Implemented permission matrix

FastAPI resolves the identity from the session. Services scope database reads, writes and WebSocket events. React uses the role to present available actions.

| Capability | Employee | IT Support | Admin |
|---|---|---|---|
| Read inventory and current device details | Currently held devices | Currently held devices or devices on active assigned tickets | All |
| Read custody history | Own rows for visible devices | No | All |
| Read maintenance | Visible devices, without vendor or cost | Same | All fields |
| Record maintenance | No | Active assigned-ticket device only | Yes |
| Manage inventory and custody | No | No | Yes |
| Request equipment / decide requests | Submit and read own | Submit and read own | Read and decide all |
| Read tickets | Own requester ID | Assigned, requested, or originally submitted on behalf of an employee | All |
| Create tickets | Self | Self or delegated employee | Self or delegated employee |
| Comment or attach files | Public, scoped tickets | Public or internal, scoped tickets | Public or internal |
| Assign, reprioritize or cancel tickets | No | No | Yes |
| Start work, request information, escalate or resolve | No | Assigned engineer only | No |
| Confirm closure | Requester of resolved ticket | Same requester rule | Same requester rule or force-close with reason |
| Reopen | Own resolved ticket | No | Closed ticket |
| Read SLA summary | No | Scoped | All |
| Manage accounts and settings, view global reports and audit logs | No | No | Yes |
| Notifications / session actions | Own | Own | Own |

An assigned ticket grants device access during ASSIGNED, IN_PROGRESS, WAITING_FOR_USER and REOPENED. Resolution, closure, cancellation or reassignment ends that grant. Another qualifying ticket or current personal custody independently preserves access. The historical ticket retains its asset reference. Embedded current equipment details follow inventory visibility.

Missing and out-of-scope objects return 404. A forbidden collection operation or disallowed action on a visible object returns 403. Session and origin checks run before object access. WebSockets require an authenticated session and the configured Origin; delivery rechecks current scope.

## Conventions

- Use JSON and Pydantic schemas with explicit allowed fields. Reject unknown input and trim text. Return UUIDs, display codes, UTC ISO 8601 times and integer resource versions. Never return credential fields.
- Lists accept `page` starting at 1, `page_size` default 25 and maximum 100, `q`, allowed filters and a validated sort key with ID tie-breaker. Respond with `items`, `page`, `page_size` and scoped `total`. Use half-open UTC ranges `from` inclusive and `to` exclusive.
- A successful creation returns 201, ordinary reads and updates 200 and no-body operations 204. Require the last observed `version` on resource mutations, including action requests. Use a version header for DELETE. Stale changes return 409 and require a fresh read.
- Cookie sessions and anti-forgery headers follow [security](06_SECURITY_DESIGN.md). Never accept actor, author, creation timestamp or deadline from the browser. Publish response models, errors and examples in OpenAPI and Swagger UI.
- Common errors use `code`, `message`, optional `fields` and `request_id`. Use 401 for missing or expired identity, 403 for prohibited operations, 404 for absent or invisible objects, 409 for conflicts, 422 for invalid fields, 429 for throttling, 503 for unavailable dependencies and 500 for unexpected failures.

## Mandatory REST inventory

Each row is one method and path. The 26 operations include four authentication, five user, seven asset, seven ticket and three report operations.

| ID | Operation | Access | Input and result |
|---|---|---|---|
| R01 | `POST /auth/register` | Disabled | Always returns 403. Administrators create staff accounts through POST /users. |
| R02 | `POST /auth/login` | Public | Email and password. Set fresh session cookie and return profile and CSRF token. |
| R03 | `GET /auth/me` | A S E | Current safe profile, role, time zone and CSRF token. Disable caching. |
| R04 | `POST /auth/logout` | A S E | Revoke session, disconnect its sockets and clear cookie, 204. |
| R05 | `GET /users` | A | Filter by role, active state or search. Also supplies assignment selectors. |
| R06 | `GET /users/{user_id}` | A | Employee detail and active responsibility counts. |
| R07 | `POST /users` | A | Name, email, role and initial password over protected transport. Return account, 201. |
| R08 | `PUT /users/{user_id}` | A | Replace editable identity, role and active state. Preserve last admin and revoke sessions on access change. |
| R09 | `DELETE /users/{user_id}` | A | Deactivate after handoff checks, preserve history, 204. |
| R10 | `GET /assets` | Scoped | Filter by type, status and permitted holder. S supplies assigned ticket context. |
| R11 | `GET /assets/{asset_id}` | Scoped | Asset detail. Full custody history only for A. S supplies ticket context. |
| R12 | `POST /assets` | A | Tag, type, brand, model, serial and purchase date. Create AVAILABLE asset, 201. |
| R13 | `PUT /assets/{asset_id}` | A | Replace editable metadata and apply allowed condition change with reason. Forbid direct holder changes. |
| R14 | `DELETE /assets/{asset_id}` | A | Retire an unassigned asset, retain historical references, 204. Return active custody first. |
| R15 | `POST /assets/{asset_id}/assign` | A | Employee ID. Reassignment additionally requires current assignment ID and reason. Return updated custody. |
| R16 | `POST /assets/{asset_id}/return` | A | Current assignment ID, destination AVAILABLE or UNDER_REPAIR and optional note. Return updated asset. |
| R17 | `GET /tickets` | Scoped | Filter by status, priority, category, SLA state, assignee and dates. Include SLA summary per row. |
| R18 | `GET /tickets/{ticket_id}` | Scoped | Full case, relevant reporter details, original asset summary, resolution and current SLA. |
| R19 | `POST /tickets` | E | Title, description and optional asset ID. Validate custody, classify, create OPEN ticket and history, 201. |
| R20 | `PUT /tickets/{ticket_id}` | A or assigned S | A replaces classification with reason or starts work. S can only start assigned work. Validate distinct command schemas. |
| R21 | `POST /tickets/{ticket_id}/assign` | A | Active support user ID and reason on reroute. Return ASSIGNED case. |
| R22 | `POST /tickets/{ticket_id}/resolve` | A or assigned S | Nonblank resolution on IN_PROGRESS. Return RESOLVED case and final SLA. |
| R23 | `POST /tickets/{ticket_id}/close` | A | Close RESOLVED ticket and record closed time. |
| R24 | `GET /reports/tickets` | A | Ticket cohort by creation date, group by status, priority or category. |
| R25 | `GET /reports/assets` | A | Current inventory counts by type and state including unassigned stock. |
| R26 | `GET /reports/sla` | A | Creation cohort, active, due, breached and resolved totals, mean resolution seconds and holiday context. |

### Proposed additional operations

These supplement §12 and are excluded from the mandatory count.

| Operation | Scope and outcome |
|---|---|
| `PATCH /auth/me` | Any active user edits own display name or time zone only. |
| `POST /auth/password` | Verify current password, set new hash, revoke sessions and require fresh login. |
| `GET /tickets/{ticket_id}/history` | Scoped, sequence-ordered visible events and comments with pagination. |
| `POST /tickets/{ticket_id}/comments` | Scoped, until CLOSED. Body text and ticket version create a timeline entry and update the ticket version, 201. |
| `GET /activity-logs` | A only. Paginate sanitized records with actor, entity, date and action filters. |
| `GET /dashboard` | Return role-scoped aggregates, actionable rows, server time and links represented by permitted filter values. |
| `GET /health/live` and `GET /health/ready` | Minimal process liveness and database readiness. No version or connection details. |

For R24–R26 default to JSON aggregates and include `as_of` and applied filters. `format=csv` streams the matching detail rows through a generator. Asset counts use the current snapshot. SLA breach flags may overlap resolved totals. Explicitly label denominators. Holiday availability is independent of the report outcome.

### Example exchange

An employee submits `POST /tickets` with an authenticated session and valid CSRF header. Illustrative payloads follow. Production responses also include full timestamps, IDs and versions.

```json
{"title":"Laptop startup failure","description":"My laptop is not starting"}
```

```json
{"code":"INC-1024","category":"Hardware","priority":"HIGH","status":"OPEN","created_at":"2026-12-21T10:00:00Z","deadline":"2026-12-21T14:00:00Z","version":1}
```

A stale assignment returns HTTP 409.

```json
{"code":"VERSION_CONFLICT","message":"This record changed. Refresh before retrying.","request_id":"req-418"}
```

## WebSocket contract

Use `/ws/events` through the same origin. Verify origin and live session before accepting. Register multiple connections per identity, send `session.ready` with server time and reconcile visible REST state. Clients cannot select other users or mutate business data over the socket.

```json
{"event_id":"evt-104","type":"ticket.updated","entity_id":"87cc726a-aca8-4b10-85c2-18b68bcf6e27","version":4,"occurred_at":"2026-12-21T10:12:00Z"}
```

| Event | Audience and client action |
|---|---|
| `ticket.created`, `ticket.assigned`, `ticket.updated`, `ticket.commented`, `ticket.resolved`, `ticket.closed` | Admin, reporter and currently assigned support. Re-fetch affected detail, timeline, queue and summary. |
| `asset.changed`, `asset.assigned`, `asset.returned` | Admin and authorized current viewers. Refresh inventory and personal asset panels. |
| `scope.changed` | Former holder or handler. Clear stale views and refresh allowed lists without revealing new ownership. |
| `session.revoked` | Target session only. Clear private state and close. Enforce revocation even if notice fails. |

Use an event ID and resource version to suppress duplicates and ignore older updates. Live notifications are best effort. Reconcile after reconnect, tab resume or stale-version response. Exponential backoff with jitter caps at 30 seconds. Stop retries on authorization failure. Use local time deltas from server timestamps for countdowns without repeated REST polling.

Allow only bounded heartbeat messages. Invalid JSON or unknown commands receive a safe error. Disconnect repeated violations with 1008 and oversized frames with 1009. Remove registrations on disconnect, error, expiration and shutdown. Isolate slow clients with bounded queues and force a fresh sync after reconnect.
