# AssetDesk · Reference coverage

This ledger reflects implementation rather than M0 proposals. Evidence refers to tracked test programs, the [progress log](PROGRESS.md) and [README](../README.md). A checked artifact is present and reviewed against its stated evidence. Deployment to production, learner credit and external publication are outside those claims.

## Assignment sections

| Source | Implementation and proof |
|---|---|
| §1 Project Overview | README.md, app/main.py, frontend/src/App.jsx • Chrome role smoke |
| §2 Objective | frontend/tests/journey.js, start.py, docker-compose.yml • browser journey and restart |
| §3 User Roles | app/api/accounts.py, app/services/tickets.py • test_identity, test_flow |
| §4 Asset Management | app/services/assets.py, frontend/src/Inventory.jsx • test_inventory, custody.js |
| §5 Ticket Management | app/models, app/services/tickets.py • test_complete |
| §6 Automatic Ticket Classification | app/services/rules.py • test_classification, intake.js |
| §7 SLA Management | app/services/rules.py, frontend/src/time.js • test_sla, display.test.js • SLA status only in UI |
| §8 File I/O Module | app/services/files.py and data/samples • test_process, test_bad_input |
| §9 Generator-Based Processing | app/services/reports.py • test_reports streaming CSV |
| §10 Decorators | app/utils/decorators.py and app/services/core.py • test_rollback, test_logout |
| §11 Exception Handling | app/utils/errors.py and app/main.py • test_boundaries, test_reports |
| §12 FastAPI Requirements | app/api and tests/required.txt • test_openapi |
| §13 Database | app/models, app/services/tickets.py and alembic/versions/008_query_performance.py • tests/migrations.py, N+1 scope checks |
| §14 External API Integration | app/services/reports.py • test_errors, test_success, Cloudflare status endpoint |
| §15 Unit Testing | tests/ • 75 pytest cases in QA |
| §16 Docker Requirement | Dockerfile and docker-compose.yml • compose readiness and persistence |
| §17 Environment Variables | .env.example and app/config.py • local and container startup |
| §18 Suggested Project Structure | app/, frontend/, alembic/, tests/, docs/, data/ • repository inspection |
| §19 Git Requirements | Local history removal requested by the owner |
| §20 Final Deliverables | Submission ledger below • README and presentation source |
| §21 Minimum Quality Requirements | pyproject.toml, frontend/eslint.config.js • Pylint, ESLint and build |
| §22 Evaluation | Rubric below • no self-awarded score |
| §23 Important Rule | README design rationale and original reference source • no personal assessment credit |
| §29 Mandatory Software Engineering Practices | app/database/repositories.py and app/config.py • DI and singleton review |
| §30 SOLID Principles | README architecture table • classifier, substitution and clock tests |
| §31 Database Design & ACID Properties | app/services/core.py • rollback, race, Docker volume persistence |
| §32 Database Design Rules | app/models and alembic/versions • migration round trip and one_active index |
| §33 Database Profiles — Development / QA / Production | app/config.py, local.py • DEV and QA executed, PROD not deployed |
| §34 Environment Variables | .env.example, app/config.py • settings checks |
| §35 .gitignore | .gitignore • git check-ignore and tracked path inspection |
| §36 .dockerignore | .dockerignore, frontend/.dockerignore • successful independent builds |
| §37 Application Logging | app/utils/logs.py • test_redaction, .local QA log inspection |
| §38 WebSocket | app/api/live.py, app/services/events.py, frontend/src/live.js • test_socket and journey.js |
| §39 Security — Authentication & RBAC | app/services/accounts.py, app/api/accounts.py • test_revoke_changes and origin denials |
| §40 Frontend | frontend/src • ESLint, production build and screens.js |
| §41 Frontend + Backend Architecture | frontend/vite.config.js, frontend/nginx.conf • browser and Compose smoke |
| §42 Code Quality — Pylint | pyproject.toml • python -m pylint app/ scored 9.81/10 |
| §43 Static Code Analysis — SonarLint | Isolated IDE extension installed • VS Code startup blocked, inspection pending |
| §44 README Documentation Requirements | README.md • all 21 required headings |
| §45 Dockerized Final Architecture | docker-compose.yml • db, migration job, backend and frontend |
| §46 Final Engineering Checklist | Engineering ledger below • unresolved items remain visible |

## REST contract

`tests/test_reports.py::test_openapi` compares all 26 method and path pairs in `tests/required.txt` to FastAPI OpenAPI. The last column distinguishes behavior tests from schema coverage. Supplementary preview, comments, profile, password, diagnostics, audit and integration endpoints are separate. The WebSocket is not a REST operation.

| ID | Mandatory operation | Router | Additional evidence |
|---|---|---|---|
| R01 | `POST /auth/register` | app/api/accounts.py | test_escalation, test_revoke_changes |
| R02 | `POST /auth/login` | app/api/accounts.py | test_wrong, identity.js |
| R03 | `GET /auth/me` | app/api/accounts.py | test_expiry, test_missing |
| R04 | `POST /auth/logout` | app/api/accounts.py | test_logout |
| R05 | `GET /users` | app/api/accounts.py | test_race |
| R06 | `GET /users/{user_id}` | app/api/accounts.py | test_scoped (denied) |
| R07 | `POST /users` | app/api/accounts.py | OpenAPI and team form source only |
| R08 | `PUT /users/{user_id}` | app/api/accounts.py | test_revoke_changes |
| R09 | `DELETE /users/{user_id}` | app/api/accounts.py | test_last_admin |
| R10 | `GET /assets` | app/api/assets.py | inventory.js |
| R11 | `GET /assets/{asset_id}` | app/api/assets.py | inventory.js |
| R12 | `POST /assets` | app/api/assets.py | custody.js |
| R13 | `PUT /assets/{asset_id}` | app/api/assets.py | test_repair |
| R14 | `DELETE /assets/{asset_id}` | app/api/assets.py | test_race (assigned denial) |
| R15 | `POST /assets/{asset_id}/assign` | app/api/assets.py | test_race |
| R16 | `POST /assets/{asset_id}/return` | app/api/assets.py | test_race |
| R17 | `GET /tickets` | app/api/tickets.py | test_priya |
| R18 | `GET /tickets/{ticket_id}` | app/api/tickets.py | test_complete |
| R19 | `POST /tickets` | app/api/tickets.py | test_priya, test_staff_intake, staff.js |
| R20 | `PUT /tickets/{ticket_id}` | app/api/tickets.py | test_priority_history_and_audit |
| R21 | `POST /tickets/{ticket_id}/assign` | app/api/tickets.py | test_complete |
| R22 | `POST /tickets/{ticket_id}/resolve` | app/api/tickets.py | test_complete |
| R23 | `POST /tickets/{ticket_id}/close` | app/api/tickets.py | test_complete |
| R24 | `GET /reports/tickets` | app/api/reports.py | test_reports |
| R25 | `GET /reports/assets` | app/api/reports.py | test_reports |
| R26 | `GET /reports/sla` | app/api/reports.py | test_reports |

## Final engineering checks · §46

- [x] FastAPI implemented — app/main.py · readiness
- [x] React frontend implemented — frontend/src/App.jsx · overview.js
- [x] PostgreSQL integrated — app/database · Chrome readiness
- [x] Database migrations implemented — alembic/versions · tests/migrations.py
- [x] ACID/transaction handling demonstrated — app/services/core.py · rollback + race + restart
- [x] Proper database constraints/indexes — app/models, alembic/versions/008_query_performance.py · migration round trip, scoped-index review and test_race
- [x] MVC/layered architecture — README architecture · inspection
- [x] Singleton pattern used appropriately — app/config.py · cached Settings
- [x] SOLID principles demonstrated — README SOLID table · test_contract and test_sla
- [x] OOP implemented — app/services/assets.py · five subtype tests
- [x] Custom exceptions implemented — app/utils/errors.py · API validation
- [x] Generators implemented — app/services/reports.py · CSV tests
- [x] Decorators implemented — app/utils/decorators.py · audited writes
- [x] Regex implemented where applicable — app/services/rules.py · text tests
- [x] External API implemented — app/services/reports.py · live check + mocks
- [x] REST APIs implemented — app/api · test_openapi
- [x] WebSocket implemented — frontend/src/live.js · four-browser test
- [x] Authentication implemented — app/services/accounts.py · identity tests
- [x] RBAC implemented — app/api/accounts.py · direct access denial
- [x] Logging implemented — app/utils/logs.py · test_redaction
- [x] `.env.example` included — .env.example · placeholders only
- [x] `.gitignore` included — .gitignore · ignored runtime data
- [x] `.dockerignore` included — two contexts · Docker builds
- [x] DEV/QA/PROD profiles supported — app/config.py · profile definitions, local DEV and QA. PROD not executed
- [x] Dockerfile included — Dockerfile, frontend/Dockerfile · builds
- [x] docker-compose.yml included — docker-compose.yml · down/up persistence
- [x] Unit tests included — tests/ · pytest results
- [x] Pylint configured/run — pyproject.toml · recorded run
- [ ] SonarLint used — VS Code extension installed. Editor update lock prevented diagnostics
- [x] Complete README included — README.md · 21 headings
- [ ] GitHub repository maintained — Excluded by current owner instructions
- [x] Architecture diagram included — README Architecture · Mermaid source
- [x] ER diagram included — README Database Design · Mermaid source
- [ ] Demo completed — docs/DEMO.md · prepared, no live presentation claimed

## Submission deliverables · §20

- [ ] GitHub repository — Excluded by current owner instructions
- [x] Working FastAPI application — app/main.py · local running site
- [x] PostgreSQL database integration — app/database/ · migration and transaction tests
- [x] Dockerfile — Dockerfile and frontend/Dockerfile · rebuilt images
- [x] docker-compose.yml — docker-compose.yml · verified startup
- [x] `.env.example` — .env.example · placeholder review
- [x] Unit tests — tests/ · 75 passing cases
- [x] API documentation — README.md and /openapi.json · verified schema
- [x] README — README.md · local and Docker paths
- [x] Architecture diagram — README.md · runtime graph
- [x] Database ER diagram — README.md · ER graph
- [x] Sample input data — data/samples/ · three input types
- [x] Sample API requests/responses — README.md · success and failure excerpts
- [x] Technical presentation — docs/PRESENTATION.md · editable Marp slides with notes
- [ ] 5–10 minute demo — docs/DEMO.md · script ready, live delivery pending

## Original evaluation weights · §22

| Category | Marks |
|---|---:|
| Core Python implementation | 15 |
| OOP & architecture | 15 |
| FastAPI/backend | 15 |
| File handling & processing | 10 |
| Exception handling & validation | 10 |
| Advanced Python | 10 |
| API / networking | 10 |
| Database | 5 |
| Unit testing | 5 |
| Docker | 5 |
| Code quality / Git / README | 5 |
| **Total** | **100** |

The 11 individual rows sum to **105**. The supplied total is **100**. Keep the discrepancy for instructor clarification. No marks have been assigned.

## Policy decisions

The seven-milestone brief supersedes the numbered planning documents. The current implementation uses integer keys, stored asset state maintained in the custody transaction, server-side opaque sessions, embedded timelines, one worker, role-specific React routes and Cloudflare Status. The public registration role is fixed to EMPLOYEE. Only the owner or admin may close a resolved request. The proposed §1 versus §3 interpretation limits assignment and full reports to ADMIN by default. Scoped support flags remain off. The earlier holiday integration, UUID proposal and admin-only close were superseded. No learner assessment has changed.

Phase 1 authentication evidence (2026-12-24): R01 deliberately returns 403 under the revised account-creation requirement. POST /users remains admin-only. See tests/test_auth_recovery.py for the recovery, session revocation and token expiry contracts.

Resource authorization evidence: tests/test_access_scope.py and tests/test_ticket_detail_queries.py cover backend object visibility and ticket-detail query growth. The full QA suite passed 79 tests with one upstream TestClient deprecation warning.
