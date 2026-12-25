# AssetDesk · 22 December 2026

The current local version supports direct ticket creation for all roles and staff submission for an employee. Ticket history records the author. SLA badges and compliance reports replace displayed deadlines. Active tickets sort by priority and then age. Cloudflare Status replaces the GitHub integration as an optional API only. The owner's request to remove local version history supersedes the original repository deliverable.

## Verification

Baseline passed 60 backend and 5 frontend tests. The revised version passed 65 backend and 6 frontend tests. The QA browser sweep exercised 19 views at 1920, 1440, 1024, 768 and 390 pixels with no document overflow. Chrome covered all roles, delegation, live routing, resolution and closure, account isolation, asset custody, report exports and error recovery. The DEV smoke check covered all three dashboards and logout. Pylint scored 9.81/10. Starlette warns about its test client transport. Docker and IDE diagnostics were outside this run.

## Modified files

- Backend controllers and services in both `app/api/` and `app/services/` — `assets.py`, `reports.py`, `tickets.py`.
- Backend tests in `tests/` — `test_reports.py`, `test_staff_intake.py`.
- Frontend dependencies in `frontend/package.json` and `frontend/package-lock.json` — Recharts, react-is, Inter Variable.
- Under `frontend/src/` — `Accounts.jsx`, `Actions.jsx`, `App.jsx`, `Insights.jsx`, `Inventory.jsx`, `Ready.jsx`, `Tickets.jsx`, `UI.jsx`, `components/ui/button.jsx`, `features/reports/Charts.jsx`, `hooks.js`, `index.css`, `main.jsx`, `time.js`.
- Browser and unit tests in `frontend/tests/` — `custody.js`, `display.test.js`, `inventory.js`, `journey.js`, `overview.js`, `screens.js`, `staff.js`.
- Documentation — `README.md`, `docs/COVERAGE.md`, `docs/DEMO.md`, `docs/PRESENTATION.md`, `docs/PROGRESS.md`.

## Earlier verification record

# AssetDesk · M7 handoff

**21 December 2026** · Local reference build available at http://127.0.0.1:5173 with API http://127.0.0.1:8000/docs. Native DEV left running. QA app servers and Compose stopped. Persistent data retained. See [README](../README.md) and [coverage](COVERAGE.md). Original files and A1 hashes unchanged. Assessments paused at 0/9 groups, 0/31 topics and 0/43 items verified.

## Verified checkpoints

| Stage | Local evidence |
|---|---|
| M1 · 0582d13 | React → FastAPI → PostgreSQL plus 503 and retry. Project-owned loopback cluster on 55432. |
| M2 · ab2430e | Identity, role gates, expiring sessions and admin team screen. Initial 10 tests passed. |
| M3 · eb7d611 | Two different QA admins raced on LAP-1023. One success, one 409, one active row. 18 tests passed. |
| M4 · 7fa092b | Local classification, SLA clock, ownership and rollback. 33 tests passed. |
| M5 · 8995663 | Four Chrome contexts verified live routing, resolution, employee closure and exclusion. Removed an extra pong after malformed input. 36 tests passed. |
| M6 · d18d3b6 | 50 tests passed including 26 OpenAPI pairs, report filters and file checks. GitHub Status live returned All Systems Operational. |
| M7 · a517226 and subsequent fixes | UTC session setting reconciled reloaded timestamps. Scoped browser selectors to table rows. Ignored Markdown in Vite after Windows locked a license file. Launcher now tolerates exited processes. Final restart, journey, live dashboards, logout, readiness and Swagger 200 verified. |

## Executed checks

- From repository root, `.\.venv\Scripts\python.exe -m pytest -q --tb=short --disable-warnings` passed **60** tests. One upstream Starlette TestClient warning about deprecated httpx support remains. `python -m pip check` reported no broken requirements. `python -m pylint app/` scored **9.81/10** under the virtual environment. Remaining suggestions concern complexity, long constraints and expressions, and dictionary syntax.
- `.\.venv\Scripts\python.exe tests/migrations.py` verified empty-schema upgrade, downgrade and upgrade (8 → 1 → 8 including the revision table). `alembic current` returned 004. `docker compose up --build -d --wait` succeeded after a registry DNS retry. Login and LAP-1023 persisted through `docker compose down` and restart. Release images rebuilt successfully.
- From `frontend`, `npm.cmd run lint`, `npm.cmd test` (5 passed) and `npm.cmd run build` succeeded. Chrome scripts ready, identity, inventory, intake, journey, reports, custody, resilience, screens and overview passed after fixes. The sweep captured 51 QA views at 390, 768 and 1440 px plus three DEV views. No body overflow detected. Selected captures inspected visually. Files are private under `.local/screens`.
- Review decisions include admin-only custody and full reports by default, owner/admin closure, one worker and a GitHub status action. No remote push, deployment or credential publication occurred.

## Open work

Next task is to complete an interactive IDE review when VS Code finishes updating. SonarQube for IDE 6.5.0 installed under `.local/review-extensions`. Two isolated launch attempts ended with “Code is currently being updated.” No scan or findings claimed. Manual assistive-technology testing, production operation and large-scale performance measurements remain unverified. GitHub publication requires explicit authorization. The [editable slides](PRESENTATION.md) and [demo script](DEMO.md) are prepared. Live presentation delivery is pending.

## Account recovery, 2026-12-24

- Implemented Phase 1 public recovery, single-use tokens, password change and session revocation. The retained registration route always returns 403.
- PostgreSQL QA suite: 74 passed. Migration 007 upgraded, downgraded and re-upgraded in a disposable schema. Browser QA verified mailbox delivery, reset and fresh sign-in. ESLint, six frontend tests and the Vite build passed.
- External SMTP delivery and Phase 2 invitations remain unverified.

## Backend audit and query-performance pass, 2026-12-24

- Added Alembic revision `008_query_performance.py` with scoped indexes for active tickets, reporter/asset history, active custody by employee, asset requests and audit actors. QA upgraded to `008`; `tests/migrations.py` still verifies `17 → 1 → 17` through upgrade/downgrade/upgrade.
- Reworked ticket detail projection to use a session-scoped user map, removing repeated per-row user lookups for comments, attachments and history; added an `actor_role` field to history entries.
- Moved SLA summary counting into `app/services/tickets.py::sla_summary` and removed an unused controller import.
- Fixed the admin user password-reset route, which was bound to the public reset-link schema and required an invalid `token`; it now uses a dedicated `AdminResetPassword` schema with `version`, `password` and `reason`. Added `test_admin_reset_password`.
- Backend suite: **75 passed, 1 warning**; changed-module Pylint remains above the configured `9.5` threshold. Frontend unchanged and still clean.

## Resource visibility and ticket query regression checks

QA ran 79 backend tests successfully. Coverage includes hidden and missing resources, role and ownership checks, CSRF, WebSocket authorization, and support asset access before and after resolution. Ticket detail was measured on a dedicated SQLAlchemy connection with distinct history actors, comment authors and uploaders. Increasing each collection from one contribution to twelve kept the SELECT count constant and within nine. The implemented permission matrix is in 04_API_DESIGN.md.
