# AssetDesk · Security design

**Boundary** · FastAPI is responsible for authentication, authorization and field-level checks. Client navigation reflects those decisions. Treat IDs, filters, versions, uploaded text, provider responses and socket frames as untrusted.

## Permission matrix

A dash means deny. “Assigned” requires current assignment to the signed-in support user. “Own” means the authenticated reporter or current asset holder. Never infer access from a guessed ID, a hidden button or a role in a submitted body.

| Operation | ADMIN | SUPPORT | EMPLOYEE |
|---|---|---|---|
| View own profile, edit display name/time zone, change password, logout | Own | Own | Own |
| List, create, edit, deactivate users or change roles | All with safeguards | — | — |
| Browse inventory and view asset details | All | Assigned case context | Own |
| View full custody history | All | — | — |
| Create, edit, retire, assign, reassign or return assets | All | — | — |
| File new ticket | — | — | Own |
| Read tickets, timeline and SLA | All | Assigned | Own |
| Add public case comment before closure | All | Assigned | Own |
| Assign support, reroute, change category or priority | All unresolved | — | — |
| Start work and resolve | All eligible | Assigned | — |
| Close a resolved ticket | All | — | — |
| Organization reports, exports, SLA monitor and audit log | All | — | — |
| Dashboard and live notifications | Organization | Assigned queue | Personal |

Public endpoints are registration, login and minimal process probes. Self-registration always creates EMPLOYEE. Reject any requested role elevation. Use an operator-only bootstrap command with securely supplied credentials to create the first admin. Disable repeat bootstrap after creation. Never ship default credentials.

- Block removal, deactivation or demotion of the final active admin. Block deactivation or incompatible role changes for current holders or staff handling unresolved cases until reassigned. Preserve reporter and handler identities on historical work.
- A support user can inspect assets currently held by the reporter of an assigned ticket and the linked device summary. Require the ticket ID on scoped asset reads and recheck the relationship. Never disclose subsequent holders or unrelated internal events.
- Apply scope in repositories before search, counts, pagination and exports. Recheck under lock for writes. Restrict response fields by audience and keep private audit metadata out of the customer timeline.

## Identity lifecycle

1. Validate email and password input. Use a maintained Argon2id library with per-password salts and benchmarked costs meeting [OWASP password storage guidance](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html). Rehash outdated parameters on subsequent successful login. Never echo, persist or log plaintext.
2. Use uniform authentication failures and rate limits by account and source. Enforce exact approved browser origins and JSON content on login and registration. Generate a fresh opaque session with a cryptographically secure random source. Persist only its digest and session metadata.
3. Use a host-only HttpOnly, SameSite=Lax cookie with path `/`, Secure under HTTPS and explicit expiry. Require HTTPS and WSS outside isolated localhost development. Use a proposed 30-minute idle and 8-hour absolute limit. Apply both server-side. See [session management](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html).
4. Return a session-bound anti-forgery token through a non-cacheable login or identity response. Send `X-CSRF-Token` on authenticated unsafe requests, including logout. Validate the token and origin. Never put credentials in URLs or browser storage. See [CSRF prevention](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html).
5. Resolve an active account on each request. Revoke immediately on logout and revoke all sessions on password, role or active-state changes. Close affected sockets and purge cached private views. Require the current password to change it.

## Real-time and input defenses

Use an exact origin allowlist and session checks on WebSocket upgrade. Check expiry and permission at delivery and on heartbeat. Bound input length, connection count, message rate and outbound queues. Reject unrecognized frames. Only the server selects recipients. Test revoked access and stale connections per [WebSocket security guidance](https://cheatsheetseries.owasp.org/cheatsheets/WebSocket_Security_Cheat_Sheet.html).

Pydantic enforces explicit write fields, enum values, length limits, date bounds, UUIDs and paging limits. Use parameterized ORM filters and allowlisted sort columns. Render issue text as plain text. Neutralize spreadsheet formulas in exported untrusted cells. Constrain local file inputs and archives to configured directories and refuse symlink escapes. Keep the holiday provider hostname fixed and never follow an arbitrary user URL.

## Error handling and audit

| Failure | Response and action |
|---|---|
| InvalidAssetError or InvalidTicketError | 422 for validation, 404 for an invisible resource. Return safe field messages. |
| InvalidStatusTransitionError or stale custody | 409 with corrective action. No partial writes. |
| SLAConfigurationError | Reject invalid startup settings. Mark readiness unavailable if required policy cannot load. |
| FileProcessingError | Operator-facing safe summary and failure exit status. Preserve original input. |
| DatabaseConnectionError | 503 and a correlation ID. Roll back and close the session. |
| Unexpected exception | Generic 500, private sanitized diagnostics and request ID. |

Python logging emits structured UTC time, level, request ID, actor ID when known, operation, result, duration and safe error code. Use DEBUG for development diagnostics, INFO for lifecycle and business operations, WARNING for authentication failures and authorization denials, ERROR for database, provider and unexpected failures, CRITICAL for unusable startup. Never record bodies, secrets, cookies, tokens, hashes, raw SQL parameters or sensitive headers.

Write successful business audit entries in the same transaction. Record failed access separately so rollbacks cannot erase the attempt. Restrict audit reads to admin and prevent ordinary edits. Correlate lifecycle, connection and cleanup events without recording message contents.

## Environment boundaries

| Profile | Data and operating policy |
|---|---|
| DEV | Isolated local data, synthetic fixtures, debug diagnostics, explicit localhost origins. |
| QA | Disposable database, controlled test accounts, deterministic provider fixtures and separate secrets. Prove clean migrations. |
| PROD | Dedicated runtime identity, restricted database permissions, separate migration credentials, TLS, explicit origins, protected documentation and no demo seed. |

Validate `APP_ENV`, database host, port, name, user, password, secret key, logging level, allowed origins, SLA settings and provider configuration at startup. Use ignored `.env`, `.env.dev`, `.env.qa` and `.env.prod` or injected equivalents. Commit only `.env.example` with safe placeholders. Keep secrets out of Vite variables and image layers. Reject unknown profiles and production placeholder secrets.

Cover §35 in Git exclusions and §36 in every Docker build context. Exclude private environment files, virtual environments, caches, logs, build outputs, editor settings, generated exports and archives. Keep Git metadata out of images. Test ignored paths and inspect the staged files and final image before publication.
