# AssetDesk · Requirements

**Capstone Project 1 — Smart IT Asset & Support Ticket Management System**

This is the design baseline for the AI-assisted reference in `AssetDesk_Reference`. The original capstone brief governs technical scope. The revised user brief governs the reference workflow and technology choices. `AGENTS.md` and `Prerequisties.md` remain intact. No learner credit follows from reference development.

Start with the [decision register](#decision-register), then review [architecture](02_SYSTEM_ARCHITECTURE.md), [data](03_DATABASE_DESIGN.md), [contracts](04_API_DESIGN.md), [experience](05_FRONTEND_DESIGN.md) and [security](06_SECURITY_DESIGN.md). Delivery uses the [roadmap](07_IMPLEMENTATION_ROADMAP.md), [test plan](08_TESTING_STRATEGY.md), [coverage ledger](09_REQUIREMENT_COVERAGE.md) and [progress record](10_PROGRESS.md).

## Functional scope

| ID | User outcome | Required behavior and acceptance |
|---|---|---|
| F01 | Access the correct workspace | Register as an employee, sign in, restore an active session, view and edit own profile and time zone, change password and sign out. The server supplies identity and role. |
| F02 | Manage staff | Admin searches employees and support staff, creates accounts, edits permitted fields, changes role and deactivates users. Preserve audit references. Block loss of the last active admin and require handoff of active responsibilities. |
| F03 | Maintain inventory | Admin lists, searches, filters, inspects, creates, edits and retires assets. Reject duplicate asset tags or serials. Display brand, model, purchase date, type, state, current holder and assignment history. |
| F04 | Track custody | Admin assigns, returns or reassigns equipment. Show employees only their current assets. Support sees relevant equipment when investigating assigned tickets. Preserve who transferred what, to whom and when. |
| F05 | Report an issue | Employee submits title and description, optionally linking a currently held asset. Save author, creation time, classification and initial history. Return a stable ticket ID. |
| F06 | Classify consistently | Local Python rules inspect title and description. Support Hardware, Software, Network, Access and Other. Apply priorities LOW, MEDIUM, HIGH and CRITICAL. “My laptop is not starting” yields Hardware and HIGH. Never send issue text to an AI service. |
| F07 | Route work | Admin views all tickets, changes priority or category, assigns or reassigns to active support staff. Support sees its own queue, reporter context, linked asset and SLA, starts investigation and records resolution. |
| F08 | Follow a case | Employee sees own list, current status, chronological history and resolution. Reporter, assigned support and admin add comments before closure. Record status, priority, category, assignee, comments and closure with actor and timestamp. |
| F09 | Monitor service | Compute deadline, remaining time, breach flag, resolution duration and mean duration. Show countdowns, approaching and overdue work. Admin can drill from a metric to matching tickets. |
| F10 | Make decisions | Admin dashboards and downloadable reports show ticket counts by status, priority and category, assets by status and type, SLA totals and averages. Use PostgreSQL records for every role. Support has queue-level SLA summaries. |
| F11 | Review accountability | Admin filters a read-only activity log by actor, action, date and entity. Keep operational errors separate from business history. Record access denials without sensitive payloads. |
| F12 | Stay current | Push authorized ticket, assignment and account changes to multiple live clients. Refresh relevant views after commit and reconcile on reconnect. Show disconnected state. |
| F13 | Process local files | An operator runs a controlled file utility for `employees.txt`, `assets.txt` and `tickets.txt`. Read, count, validate, deduplicate, write accepted and rejected records, append a run summary and archive processed input. Supply independent samples. |
| F14 | Plan coverage | Show public holidays alongside admin SLA reports using a free external API via Python `requests`. A failed lookup leaves core reports usable. Holidays do not pause elapsed SLA time. |

## Business rules proposed for review

**Assets.** Types are Laptop, Monitor, Keyboard, Mouse and Printer. Create in AVAILABLE. Assignment changes AVAILABLE to ASSIGNED. Return releases custody to AVAILABLE or UNDER_REPAIR. Repair completion restores AVAILABLE. Admin may mark equipment LOST or RETIRED, closing any active custody in the same transaction with a reason. Recovery from LOST requires an audited return to AVAILABLE or UNDER_REPAIR. RETIRED is terminal. Reassignment closes one interval and opens the next atomically.

**Tickets.** OPEN has no assignee. Routing yields ASSIGNED. Starting work yields IN_PROGRESS. A nonblank resolution sets RESOLVED and the resolution time. Admin closes a resolved ticket, recording CLOSED and the closed date. Rerouting an unresolved assigned or in-progress issue returns it to ASSIGNED without restarting the deadline. No silent skips or edits to closed cases. Additional information is appended to preserve history.

**Classification.** Apply ordered, versioned rules, highest severity first with explicit tie order. Use a conservative Other / MEDIUM fallback. Admin corrections require a reason. A rule change never silently reclassifies existing records.

**Time.** Adopt the example targets of 2, 4, 8 and 24 elapsed hours for CRITICAL, HIGH, MEDIUM and LOW respectively. Use aware UTC timestamps and Python `datetime`. Deadline equals creation plus the target selected for the current priority. Retain the target and priority changes in history. A priority edit before resolution recalculates from creation. Freeze elapsed time at resolution. A ticket breaches strictly after its deadline. At equality it is due. Average only resolved or closed tickets, counting each once. Show no average for an empty cohort. Default warning window is the last quarter of the target.

## Non-functional acceptance

| ID | Requirement | Release evidence |
|---|---|---|
| N01 | Protect credentials, private APIs, sockets, logs and records | Denial tests for roles, ownership, inactive sessions and forged input. No secrets in Git, images, browser bundles or logs. |
| N02 | Preserve data integrity | PostgreSQL constraints, migrations, multi-write rollback, competing assignment and restart tests. |
| N03 | Keep large lists usable | Bounded server pagination, indexed filters, aggregate queries and streaming exports. Demonstrate bounded memory with increasing report sizes. |
| N04 | Maintain understandable code | Layer boundaries, PEP 8, naming, type hints, docstrings, reusable JSX and helpful JSDoc. Review Pylint, ESLint and SonarQube for IDE evidence. |
| N05 | Keep the UI accessible | Responsive navigation, visible focus, keyboard operation, text status, labeled forms, retry, loading, empty and failure states. Every control performs a verifiable action. |
| N06 | Operate reproducibly | Local Windows and clean Docker Compose setup, DEV/QA/PROD isolation, redacted structured logs, health checks and documented recovery. |
| N07 | Keep work auditable | Free tools and libraries, original implementation, incremental Git history, GitHub delivery, at least 20 unit tests and all submission materials. |

## Decision register

| Source tension or gap | Proposed resolution |
|---|---|
| Prerequisite gate and tutoring vs revised assignment | Pause A1. Separate reference work, learner evidence and original files. Resume assessments only on request. |
| §1 gives support broad assignment and reporting duties. §3 and the revised product brief give admin those controls. | Default to admin-only custody changes and organization reports. Provide support with scoped investigation and queue metrics. Confirm scope before granting any broader access. |
| §13 recommends PostgreSQL while §§20 and 31 require it | Require PostgreSQL with SQLAlchemy, Psycopg and Alembic for all application environments. |
| Backend focus and two-service sketch vs §§38–45 | Ship a React client, FastAPI and PostgreSQL in three Compose services. Include WebSockets. |
| Frontend language options and SonarLint terminology | Use JavaScript ES6+ and JSX exclusively. Record SonarQube for IDE evidence under the original SonarLint item. |
| §12 omits history, profile editing and log routes | Preserve all 26 verbatim. Mark supplementary operations separately. DELETE preserves historical references. |
| §17 single environment example vs §33 profiles | Track only a safe template. Select private settings per profile without source edits. |
| §§22–23 contain a scoring mismatch and the brief jumps to §29. The prerequisite setup reference is missing. | Listed weights total 105 against a stated 100. Retain every category and defer scoring to the evaluator. Do not invent §§24–28. Document reproducible setup in the final README. |
| Originality and AI assistance | Credit the reference workflow, document choices and retain original Git history. Keep classification deterministic and local. |
