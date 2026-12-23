# AssetDesk · Implementation roadmap

**Current boundary** · M0 is documentation and environment inspection only. Wait for the next development instruction before creating code, tooling files, repositories or services. The reference project lives entirely inside `AssetDesk_Reference`.

## Delivery sequence

| Milestone | Scope and dependency | Working outcome and exit evidence |
|---|---|---|
| M0 · Plan | Read all sources and inspect tools | Ten planning documents, conflicts, verified inventory and preflight findings. No learner credit. |
| M1 · Foundation | After authorization. Verify Docker readiness, free tooling and runtime compatibility. Establish local Git, ignore files, profile template, isolated dependencies, JS shell, FastAPI and PostgreSQL. | A minimal connectivity screen reads real API readiness backed by a database query. Initial Alembic baseline upgrades. Local and three-service Compose startup, safe failure checks and lint smoke recorded. |
| M2 · Identity | M1. Add users, sessions and audit, first-admin setup, public registration, role shell, staff management and personal settings. | Login, profile, admin account changes, logout and denied access verified from UI to database. R01–R09 plus profile operations. |
| M3 · Inventory | M2. Implement domain classes, migrations, inventory, custody history, employee asset view and admin transfers. | R10–R16. Verify two competing assignments, return, repair, loss, retirement and restricted visibility. |
| M4 · Intake | M3. Add tickets, initial history, local classification and SLA calculator. | Employee reports an issue on a held asset and sees a timeline. Admin sees the same record. R17–R19, scoped history and comments, transaction fault tests. |
| M5 · Resolution | M4. Add routing, support queue, reporter equipment, priority changes, countdowns, resolution and closure. | R20–R23. All roles complete an end-to-end case. Former handlers lose access after reassignment. Test valid and forbidden transitions. |
| M6 · Insights | M5. Complete all three dashboards, audit screen, SLA monitor, report downloads and holiday integration. Build the independent file processor and samples as a separate task. | R24–R26 and supplementary dashboard/log reads. Reconcile counts with SQL. Verify streaming, recovery, five external API outcomes and all file operations. |
| M7 · Live updates | M6. Deliver authorized socket events for implemented flows and live session revocation. | Two browsers reflect committed changes without REST polling. Test concurrent clients, revoked scopes, malformed input, reconnect, disconnect and cleanup. |
| M8 · Release verification | M7. Complete QA, accessibility, regression, profile isolation, migration and Docker recovery checks. | Test and lint evidence, SonarQube for IDE findings and fixes, clean-machine rehearsal, no unresolved release blocker. |
| M9 · Handoff | M8. Reconcile reference evidence with all §20, §44 and §46 requirements. | Verified GitHub history, final diagrams, README, sample requests and data, slides and a rehearsed 5–10 minute demo. Record actual delivery separately. |

## Working agreement for each feature

1. Inspect the current files and changes. Select one feature and locate its requirements, API IDs and tests.
2. Explain the proposed change and affected permissions briefly. Resolve any relevant policy gap before expanding access.
3. Implement the smallest complete workflow across persistence, API and UI where applicable. Use an independent operator entry point for offline files.
4. Write positive, negative and edge tests with the feature. Execute available checks, reproduce failures, fix them and rerun. Verify real data through the browser when a screen changes.
5. Update [coverage](09_REQUIREMENT_COVERAGE.md) and [progress](10_PROGRESS.md) with commands, outcomes, limitations and evidence. Use focused Git commits and maintain the README throughout. Publish only authorized project material to GitHub.

No permanent mock endpoints, fabricated dashboard counts or unexecuted test claims. Keep A1 and the personal prerequisite checklist outside the reference workflow. Use Windows PowerShell-compatible instructions and lock repeatable dependency versions once verified.

## Release planning

Maintain a GitHub repository for the reference only. Do not include learner data, local secrets or generated archives. Document the origin of the reference and how each class, dependency, decorator, transaction, generator, request and event contributes.

The final README must cover the overview and use cases, features, architecture, actual stack, prerequisites, folder map, environment profiles, native and Docker setup and shutdown, frontend setup, migrations, tests, Pylint, ESLint, SonarQube for IDE, REST examples, Swagger, WebSocket flow and events, security, ER diagram and constraints. Include verified URLs and development connection guidance. Troubleshoot database readiness, occupied ports, image build, migration, frontend API access, WebSocket and missing configuration failures. Label optional demo accounts as development-only. Include future improvements.

**Demo plan** · Show three signed-in roles. Assign a laptop, report startup failure, observe classification and due time, route and resolve in Support, close as Admin, then reconcile the employee timeline, live notifications, audit log and reports. Reserve time for rollback evidence, diagrams, tests and reproducible startup.
