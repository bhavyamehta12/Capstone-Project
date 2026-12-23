# AssetDesk · Requirement coverage

**M0 baseline** · Design mappings only. Blank boxes mean that final evidence is pending. Update a box only after checking the actual artifact or behavior and linking evidence in [progress](10_PROGRESS.md). Keep learner assessment records separate.

## Source traceability

| Capstone sections | Design and scope | Delivery and checks |
|---|---|---|
| §§1–3 | [F01–F14](01_REQUIREMENTS.md), [permission matrix](06_SECURITY_DESIGN.md) | M2–M7, T01–T11 |
| §§4–7 | Asset hierarchy, custody, ticket fields, deterministic rules and SLA | M3–M5, U05–U21, T03–T06 |
| §§8–11 | [File utility, generators, decorators](02_SYSTEM_ARCHITECTURE.md), typed errors | M2–M6, U22–U25, T01, T07, T10 |
| §12 | [R01–R26](04_API_DESIGN.md), Pydantic, dependency injection and OpenAPI | M2–M6, T01 |
| §§13–15 | [Schema](03_DATABASE_DESIGN.md), requests integration and [test minimum](08_TESTING_STRATEGY.md) | M1–M8, U01–U30, T11–T12 |
| §§16–19 | Docker, environment, layout and incremental Git | M1–M9, T12, T14 |
| §§20–23 | Submission, code quality, evaluation and original work | M8–M9, T14 and delivery evidence |
| §§29–32 | Layering, Singleton, SOLID, ACID, normalization and migrations | M1–M8, T03–T04, T12, T14 |
| §§33–37 | Profiles, secrets, ignore files, logs | M1–M8, T08, T12 |
| §§38–41 | [Sockets](04_API_DESIGN.md), access and [role screens](05_FRONTEND_DESIGN.md) | M2–M7, T02, T05, T09, T13 |
| §§42–45 | Lint, SonarQube for IDE, [README and release](07_IMPLEMENTATION_ROADMAP.md), clean deployment | M8–M9, T12–T14 |
| §46 | All items below | Review each item against final evidence |

## Final engineering checklist · 34 items

- [ ] FastAPI implemented — M1 · API readiness and OpenAPI smoke
- [ ] React frontend implemented — M6 · Three role workflows using live records
- [ ] PostgreSQL integrated — M1 · Native and Compose database probes
- [ ] Database migrations implemented — M1–M5 · Empty and populated revision runs
- [ ] ACID/transaction handling demonstrated — M3–M8 · Rollback, concurrency and restart evidence
- [ ] Proper database constraints/indexes — M3–M5 · Schema inspection and query plans
- [ ] MVC/layered architecture — M1–M5 · Route-to-service-to-repository review
- [ ] Singleton pattern used appropriately — M1 · Shared immutable settings test
- [ ] SOLID principles demonstrated — M3–M9 · Five examples and contract tests in README
- [ ] OOP implemented — M3 · Five asset types and custody contracts
- [ ] Custom exceptions implemented — M2–M6 · Typed failures and safe responses
- [ ] Generators implemented — M6 · Export memory measurements
- [ ] Decorators implemented — M2–M6 · Four decorators exercised
- [ ] Regex implemented where applicable — M4 · Classification rule tests
- [ ] External API implemented — M6 · Five outcomes and live provider smoke
- [ ] REST APIs implemented — M6 · R01–R26 contract checks
- [ ] WebSocket implemented — M7 · Multi-client delivery and cleanup
- [ ] Authentication implemented — M2 · Login, logout, session and password tests
- [ ] RBAC implemented — M2–M7 · Role, ownership and socket denials
- [ ] Logging implemented — M1–M8 · Level coverage and redaction proof
- [ ] `.env.example` included — M1 · Safe template and profile tests
- [ ] `.gitignore` included — M1 · Git ignored-path checks
- [ ] `.dockerignore` included — M1 · Both contexts inspected
- [ ] DEV/QA/PROD profiles supported — M1–M8 · Isolation and fail-closed configuration
- [ ] Dockerfile included — M1 · Backend and frontend image builds
- [ ] docker-compose.yml included — M1–M8 · Clean startup and persistence
- [ ] Unit tests included — M8 · At least 20 passing unit tests and report
- [ ] Pylint configured/run — M8 · Config and execution log
- [ ] SonarLint used — M8 · SonarQube for IDE findings and corrections
- [ ] Complete README included — M9 · §44 walkthrough on clean checkout
- [ ] GitHub repository maintained — M1–M9 · Verified remote with incremental history
- [ ] Architecture diagram included — M9 · Runtime diagram matches release
- [ ] ER diagram included — M9 · ER diagram matches applied schema
- [ ] Demo completed — M9 · Actual demo evidence

## Submission deliverables · 15 items

- [ ] GitHub repository — M9 · Remote URL and meaningful commit history
- [ ] Working FastAPI application — M8 · Verified application startup and role paths
- [ ] PostgreSQL database integration — M8 · Migration, transaction and restart results
- [ ] Dockerfile — M8 · Reproducible images
- [ ] docker-compose.yml — M8 · Three-service startup and shutdown
- [ ] `.env.example` — M1 · Versioned placeholder configuration
- [ ] Unit tests — M8 · Suite and execution evidence
- [ ] API documentation — M9 · OpenAPI plus authentication and error guide
- [ ] README — M9 · All §44 topics verified
- [ ] Architecture diagram — M9 · Reconcile [design](02_SYSTEM_ARCHITECTURE.md) with working deployment
- [ ] Database ER diagram — M9 · Reconcile [ER design](03_DATABASE_DESIGN.md) with migrations
- [ ] Sample input data — M6 · Synthetic employee, asset and ticket fixtures
- [ ] Sample API requests/responses — M9 · Replayed success and error examples
- [ ] Technical presentation — M9 · Final slide deck and walkthrough
- [ ] 5–10 minute demo — M9 · Timed delivery and demonstration record

## Additional reference requirements

Verify the JavaScript-only Vite and shadcn/ui configuration, React Router, Lucide, Tailwind, TanStack Table, ESLint and JSDoc under T13–T14. Confirm SQLAlchemy with Psycopg and Alembic under T12. Check all F01–F14 and N01–N07, including file processing and all supplementary UI operations, even when the original checklist uses a broader label.
