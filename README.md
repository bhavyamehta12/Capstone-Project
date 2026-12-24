# AssetDesk

An AI-assisted reference implementation of **Smart IT Asset & Support Ticket Management System**. The personal learning assessment is separate. The original briefs and practice folder are outside this repository.

## Project Overview

AssetDesk tracks equipment custody and the path from a reported issue to a verified resolution. Start at [the local workspace](http://127.0.0.1:5173/) after launching. Read [progress](docs/PROGRESS.md), [coverage](docs/COVERAGE.md) and the [seven-minute walkthrough](docs/DEMO.md). Numbered planning documents describe the earlier M0 proposal. This README and the executable contracts supersede design assumptions.

## Features

- Employees see their assigned devices, report problems with or without equipment, preview server classification, comment and close their resolved tickets.
- Support sees assigned cases and submitted requests, ordered by priority within active work. Equipment access is limited to active reporters. Start investigation, add notes and resolve with a nonblank explanation.
- Admin can manage staff, track custody, transfer and return equipment, route work, override priority, close resolved cases, view audit records, filter reports and export CSV.
- All three roles can submit tickets. Staff may supply an active employee ID to report on their behalf. The employee becomes the requester. The signed-in author stays on the timeline. Only the assigned engineer can start or resolve the case.
- The API checks for overdue active tickets at startup and every minute. Each breach creates one inbox notification per active administrator, even when nobody opens the dashboard.
- SLA status remains visible in ticket details, reports and CSV without countdowns or due dates. The API retains its original time fields. Ticket volume groups creation dates by active day in IST.
- Search and filters survive opening a detail panel. Private live events invalidate affected views. All dashboards use PostgreSQL data.

## Architecture

```mermaid
flowchart LR
  Browser[React views] --> Proxy[Vite or Nginx]
  Proxy -->|REST| API[FastAPI controllers]
  API --> Service[Services and policies]
  Service --> Repo[SQLAlchemy queries and repositories]
  Repo -->|Psycopg| PG[(PostgreSQL)]
  Service -->|After commit| Hub[Event queue]
  Hub -->|Authorized WebSocket| Browser
  Service -->|Staff action via requests| Network[Cloudflare Status]
```

React is the view. Pydantic input models constrain FastAPI controllers. `app/services/core.py` coordinates command commit, rollback and publication. `app/database/repositories.py` encapsulates common fetch, search and paging. Feature-specific projections use SQLAlchemy. A cached immutable `app/config.py` settings instance is the process Singleton. `app/database/__init__.py` creates a pool and factory. Sessions are short lived.

| SOLID principle | Implementation and evidence |
|---|---|
| Single responsibility | `app/services/rules.py` classifies and computes SLA independently of HTTP. See `tests/test_tickets.py`. |
| Open/closed | Ordered rule entries add matches without changing intake. Cases include punctuation, tie order and fallback. |
| Liskov substitution | `app/services/assets.py` composes Specs with five Asset subclasses. `test_contract` applies the same diagnostic contract to each. |
| Interface segregation | The read-side scope returns a query while mutation commands accept narrow, distinct Pydantic inputs. `test_complete` rejects generic closure. |
| Dependency inversion | The API injects a principal, unit of work and clock. Tests replace the clock and failing session without changing business code. |

The service decorators in `app/utils/decorators.py` preserve callable signatures. Access checks run before mutations, the audit decorator flushes inside the transaction, and timing runs even on failure. `app/services/reports.py` yields CSV lines over 200-row batches so the exporter does not retain the whole result. It closes the cursor in a finally block and uses the request session for the stream.

## Technology Stack

Python, FastAPI, Pydantic, SQLAlchemy, Psycopg, Alembic, PostgreSQL, Argon2, Python requests and Uvicorn. React with JavaScript ES6+ and JSX, Vite, React Router, Tailwind, shadcn/ui Button, Radix primitives, TanStack Table, Recharts, Inter Variable and Lucide. Pytest, ESLint, Pylint, Playwright, Docker Compose and local Git. See [third-party notices](frontend/NOTICE.md).

## Prerequisites

Choose either Docker with Compose or a native Windows setup. The native path was exercised on Windows with Python 3.14, PostgreSQL 19 utilities, Node 24, npm 11. Use installed Chrome for the Playwright scripts. The Compose path builds inside containers without host Python or Node. All commands below use PowerShell from `AssetDesk_Reference` unless a directory change is shown.

## Project Structure

| Path | Responsibility |
|---|---|
| `app/main.py`, `app/config.py` | App, startup, profiles, middleware, error handling |
| `app/api/`, `app/schemas/` | Controllers, command validation, sessions and sockets |
| `app/services/`, `app/utils/` | Policies, transactions, notifications, reports, files, decorators, exceptions and logs |
| `app/models/`, `app/database/`, `alembic/` | ORM, session factory, repositories and revisions |
| `frontend/src/`, `frontend/tests/` | JSX pages, shared UI, hooks, clients and browser checks |
| `tests/`, `data/samples/`, `docs/` | QA suite, synthetic text files and review evidence |

## Environment Setup

Share only `.env.example`. Native startup generates private `.env.dev` and `.env.qa` once. `APP_ENV` selects dev, qa or prod. The base `.env` is overlaid by the profile file and then process variables. Database names must be `assetdesk_dev`, `assetdesk_qa` or `assetdesk_prod`. Never reuse a production credential for local work.

Set DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD, SECRET_KEY, ORIGIN and LOG_LEVEL. Use independent random secrets, at least 16 characters for the database password and 32 for the signing key. SESSION_MINUTES defaults to 480. Positive SLA_CRITICAL, SLA_HIGH, SLA_MEDIUM and SLA_LOW values are hours. Support assignment and scoped SLA reporting flags default off. No secret belongs in Vite.

A private `.env.prod` requires an HTTPS origin, TLS termination with WSS, separate database credentials and secure operational provisioning. No production environment or public deployment is included. Use a single backend worker. Local development uses loopback and plain HTTP only.

## Local Development Setup

On this machine the repository directory is `C:\Users\Dell\Desktop\IT_Asset_Management\AssetDesk_Reference`. On another machine enter the equivalent checkout. For the first native installation run the following commands.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Push-Location frontend
npm.cmd ci
Pop-Location
.\Start.cmd
```

For subsequent use run `.\Start.cmd`. To restart run `.\Start.cmd --restart`. To stop the app run `.\Start.cmd --stop`. The launcher starts a dedicated SCRAM-protected PostgreSQL cluster on 127.0.0.1 port 55432, separate from any default service. It upgrades the selected database, seeds fictional records and starts the API and Vite as background processes. Stop both app profiles before optionally stopping this private cluster with `.\.venv\Scripts\python.exe local.py stopdb`. Its persistent files and keys are in `.local`. Never remove this folder as a troubleshooting step.

| Profile | Browser | Direct API | Swagger |
|---|---|---|---|
| DEV | http://127.0.0.1:5173 | http://127.0.0.1:8000 | http://127.0.0.1:8000/docs |
| QA | http://127.0.0.1:5174 | http://127.0.0.1:8001 | http://127.0.0.1:8001/docs |

Open `/diagnostics` on the browser origin to check the database connection and Retry. Use separate browser profiles for simultaneous sessions, including DEV and QA. Cookie scope is host-wide. The direct backend readiness path is `/health/ready`.

## Frontend Setup

The Vite React JavaScript layout uses `.jsx` for components, `.js` for utilities, `@` aliases in jsconfig and Vite, and `"tsx": false` in components.json. To run manually after native initialization, stop the launcher's app processes first. In one terminal set `$env:APP_ENV='dev'` and run `.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log`. In another terminal enter `frontend` and run `npm.cmd run dev`. The Vite proxy strips `/api` and forwards `/ws/events`.

## Docker Setup

Stop native DEV first to release port 5173. Start Docker Desktop. The Windows helper creates a private developer `.env` only when absent. For custom deployments populate the template privately and align APP_ENV and DB_NAME. Compose supplies service host `db` and port 5432 internally. PostgreSQL storage is a named volume. A migration container exits successfully before the backend and Nginx accept traffic.

```powershell
.\ComposeSetup.cmd
docker compose config --quiet
docker compose up --build
```

The browser remains http://127.0.0.1:5173 and Swagger is proxied at `/api/docs`. Start detached with `docker compose up --build -d --wait`. Once per **fresh demo database** only, from another terminal, create and retain its matching demo sign-in file.

```powershell
if (!(Test-Path .local/docker-accounts.json)) {
    docker compose exec -T backend python -m app.seed
    if ($LASTEXITCODE -eq 0) {
        New-Item -ItemType Directory -Force .local | Out-Null
        docker compose cp backend:/srv/.local/dev-accounts.json .local/docker-accounts.json
    }
}
docker compose ps
docker compose down
```

Keep the private file for later starts. Restarting with `docker compose up -d --wait` keeps the existing volume. Do not pass the volume removal flag. Native and Compose databases are independent.

## Database Migration

From the root set `$env:APP_ENV='qa'` in a dedicated QA shell. Use `.\.venv\Scripts\python.exe -m alembic history`, `.\.venv\Scripts\python.exe -m alembic current` and `.\.venv\Scripts\python.exe -m alembic upgrade head`. The chain is 001 public sequences, 002 identity and audit, 003 custody, 004 cases. Run `.\.venv\Scripts\python.exe tests/migrations.py` to exercise upgrade, downgrade to base and re-upgrade only inside a newly allocated disposable QA schema. Never downgrade a working database without a recovery plan.

## Testing

```powershell
.\Start.cmd --qa
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe tests/migrations.py
Push-Location frontend
npm.cmd test
npm.cmd run build
node tests/ready.js
node tests/identity.js
node tests/inventory.js
node tests/intake.js
node tests/staff.js
node tests/journey.js
node tests/reports.js
node tests/custody.js
node tests/resilience.js
node tests/screens.js
Pop-Location
.\Start.cmd --qa --stop
```

Use `--qa --restart` if QA is already running. Pytest checks the loopback QA name, port and host before integration tests. Tests add fictional QA records. The browser scripts expect the generated QA accounts, the native QA server and Chrome. `frontend/tests/overview.js` is a separate local DEV smoke check. Keep generated captures under ignored `.local/screens`. The optional staff API at `GET /integrations/network-status` checks public Cloudflare status on demand. Unit tests cover five outcomes without relying on the network.

### Offline text processing

```powershell
New-Item -ItemType Directory -Force data\runs | Out-Null
Copy-Item data\samples\*.txt data\runs
.\.venv\Scripts\python.exe -m app.services.files data/runs
```

Use a private staging directory with no unprocessed files before copying samples. Format is UTF-8, one CSV record per line, no header. Employee columns are code, name, email. Asset columns are tag, type, brand, model, serial, purchase date. Ticket columns are code, reporter code, title, description. The command counts physical lines, whitespace words and decoded characters, writes validated first occurrences and rejected line numbers with reasons, appends `runs.log` and archives completed input. It never creates accounts or imports credentials.

## Linting

From the root use `.\.venv\Scripts\python.exe -m pylint app/`. From `frontend` run `npm.cmd run lint`. Pylint settings are in pyproject.toml. See [QA evidence](docs/PROGRESS.md) for outstanding suggestions.

## SonarLint

SonarQube for IDE is the extension used for this requirement. Use the Extensions panel to select `SonarSource.sonarlint-vscode` in the chosen VS Code profile. Review Python and JavaScript diagnostics in Problems. Check authorization, long functions, repeated branches, secrets and resource cleanup. Record actual rules and fixes separately from Pylint. An installed extension alone is insufficient evidence of a scan.

## API Documentation

Open [OpenAPI](http://127.0.0.1:8000/openapi.json) or [Swagger](http://127.0.0.1:8000/docs). The [route ledger](docs/COVERAGE.md) has all 26 required pairs. The browser calls relative `/api` paths. All writes need the configured browser Origin. Send JSON email and password to `POST /auth/login`. Retain the HttpOnly cookie and use the returned `csrf` as `X-CSRF-Token` for authenticated mutations. Reload with `GET /auth/me`. Browser HTTP requests must use the configured UI origin. Swagger primarily documents the schema.

Use `POST /tickets` for all roles. Employees can add an owned numeric `asset_id`. Staff can add `requester_code` with an active employee ID for a delegated request.

```json
{"title":"My laptop is not starting","description":"The power LED stays off."}
```

Illustrative 201 response excerpt for a controlled 10:00 IST creation.

```json
{"id":42,"code":"INC-1042","status":"OPEN","category":"Hardware","priority":"HIGH","rule":"power","version":1,"breached":false}
```

For an admin, `POST /tickets/42/assign` accepts `{"version":1,"assigned_to":2}`. The assigned support user starts via `PUT /tickets/42` with `{"status":"IN_PROGRESS","version":2}` and resolves via `POST /tickets/42/resolve` with `{"version":3,"resolution":"Replaced the charger"}`. The owner or admin sends `{"version":4}` to `/tickets/42/close` using POST. Use actual returned IDs and versions. For comments use `POST /tickets/42/comments` with message and version. History is embedded in detail.

Use `number` and `size` for pagination, `q` for search, `start` and `end` for inclusive IST report dates and `format=csv` for streaming. Asset report dates apply to purchase. Ticket and SLA dates apply to creation. A stale version returns 409. A different employee requesting a private case receives HTTP 404, for example `{"detail":"Ticket not found","request_id":"example"}`. Other outcomes include 401 expired, 403 denied, 422 validation, 429 throttled and 503 unavailable.

## WebSocket Documentation

Use `ws://127.0.0.1:5173/ws/events` locally or WSS behind TLS. The cookie and exact Origin are checked on upgrade. A ready message causes an authorized data refresh. Small post-commit notifications such as `{"type":"ticket.changed","id":42,"version":3}` contain no ticket text. The browser re-reads its scoped data. Other types include `asset.changed`, `account`, `scope.changed` and `refresh`. A client may send `{"type":"ping"}`. Invalid frames receive an error and repeated misuse closes the connection. On network interruption the client reconnects with backoff and resynchronizes. Revocation closes the socket. The in-memory queues require one API worker.

## Security

Only administrators can create accounts through Team. The legacy registration endpoint returns 403 for every caller. Team creates accounts through the admin-only users endpoint. Native development startup stocks a demo workstation for each active account and seven spare devices. Argon2id hashes passwords. A revocable, expiring server-side session stores a digest, with an HttpOnly SameSite cookie, secure transport outside local use, CSRF checks, throttling and server-side object permissions. Admin-only global reports and custody changes are the default proposal for the §1/§3 ambiguity. Separate SUPPORT_ASSIGN and SUPPORT_REPORT options default false. They permit only narrow API access to assignment for active case reporters and assigned SLA reports respectively. They are not instructor-approved grants.

Keep generated private credentials, session material, exports and logs out of Git. Timeouts, safe errors and request IDs protect operational diagnostics. Logs under `.local` use rotating files plus console output. The runtime classifier never sends text to external services. This local reference has not undergone a production security review.

## Database Design

```mermaid
erDiagram
    users ||--o{ sessions : authenticates
    users ||--o{ asset_assignments : receives
    users ||--o{ asset_assignments : assigns
    users o|--o{ asset_assignments : returns
    assets ||--o{ asset_assignments : tracks
    users ||--o{ tickets : reports
    users o|--o{ tickets : handles
    assets o|--o{ tickets : concerns
    tickets ||--|{ ticket_history : records
    users ||--o{ ticket_history : authors
    users o|--o{ activity_logs : performs
```

All seven application tables use integer keys. Human-readable employee codes, ticket codes, serials and tags are unique. Foreign keys retain historical links. Check constraints enforce states, timestamps and SLA targets. One partial unique index permits one unreturned assignment per device. Under READ COMMITTED, transitions lock rows and validate versions. Assignment updates the stored asset state and custody interval in one transaction.

```mermaid
stateDiagram-v2
    [*] --> OPEN
    OPEN --> ASSIGNED : route
    ASSIGNED --> IN_PROGRESS : start
    IN_PROGRESS --> ASSIGNED : reroute with reason
    IN_PROGRESS --> RESOLVED : resolution note
    RESOLVED --> CLOSED : reporter or admin
```

**ACID evidence.** `tests/test_tickets.py` forces audit insertion failure and checks that ticket, timeline and notifications roll back. `tests/test_inventory.py` verifies uniqueness, legal transitions and two competing connections with one winner. Compose restart preserved account access and custody. UTC timestamps produce IST displays. Elapsed targets are 2/4/8/24 hours in descending severity. Overrides retain creation time. Equality is due now. Resolution freezes the result. Closed tickets contribute to the average just once.

## Troubleshooting

| Symptom | Check |
|---|---|
| Database unavailable | Inspect `.local/database.log`, PostgreSQL tools and port 55432. Use `/diagnostics` to retry. |
| Port in use | Stop the matching AssetDesk profile or Compose project. Never terminate unrelated processes. |
| Docker pull or build fails | Verify Docker Desktop and registry DNS. Retry when reachable. Inspect `docker compose ps`. |
| Migration failure | Verify selected profile, permissions, current revision and pending history before retrying. |
| API or WebSocket failure | Use 127.0.0.1 consistently. Check ORIGIN, frontend proxy, connection status and `.local/dev-api.log`. |
| Missing configuration | Check private profile names, permitted values and secret lengths. Preserve real environment files. |
| Session expired | Sign in again. Use separate browser profiles when testing roles or QA. |

## Demo Credentials

Generated development-only identities live in `.local/dev-accounts.json`. Open this private file in your editor and use the matching email/password pair. Choose `priya` for EMP-102 with LAP-1023, `admin` for Maya, `support` for Arjun or `sam` for EMP-103. Use `.local/qa-accounts.json` only for QA and `.local/docker-accounts.json` for the separate container database. Generated files contain initial credentials and are not updated by later password changes. Never paste them into issues, Git or chat.

## Future Improvements

Consider organization-managed identity, durable multi-worker event distribution, cursor pagination for long histories, dedicated operational backups and role-specific accessibility review before any production rollout.

## Equipment and ticket visibility

Administrators manage the entire inventory and can select their own equipment. Support sees personal equipment and equipment held by requesters on active cases assigned to that agent. Employees see only their own currently assigned equipment and tickets for which they are the requester, including tickets submitted by staff on their behalf. Equipment ownership never grants access to another person's tickets. The inventory visibility dropdown narrows server-authorized results. Administrators can assign equipment to any active account.

The expanded blueprint additionally proposes separate Support Lead, Asset Manager, User Administrator and System Administrator responsibilities, database-managed permissions, support groups, internal notes and more extensive lifecycle and SLA policies. These exceed the current three-role implementation. Original capstone deliverables still open are listed in docs/COVERAGE.md.

## Password recovery

Use **Forgot password?** on the sign-in page. AssetDesk sends up to three recovery messages per active account in a rolling hour. Links expire after 15 minutes. A successful reset revokes all sessions and outstanding links.

Native DEV and QA without SMTP write messages into the private, ignored `.local/dev-mail` and `.local/qa-mail` folders respectively. Open the latest message for your test account. Production delivery requires a TLS SMTP server. Set `SMTP_HOST`, `SMTP_PORT` (default 465), and `SMTP_FROM`. Set `SMTP_USER` and `SMTP_PASSWORD` when the server requires authentication.
