# AssetDesk · Progress and development environment

**21 December 2026 · M0 planning review**  
Scope is the AI-assisted reference under `AssetDesk_Reference`. No application implementation, package installation, Git initialization, database migration or service startup took place in this phase.

## Status

| Track | State | Evidence or next gate |
|---|---|---|
| Source review | Complete | Read `AGENTS.md`, `Capstone_1_IT_Asset_Ticket_Management_README.md`, `Prerequisties.md` and the revised brief. See [decisions](01_REQUIREMENTS.md#decision-register). |
| Architecture and planning | Ready for review | Ten documents covering roles, business rules, data, REST, real time, UI, security, incremental delivery, tests and coverage. |
| Application milestones M1–M9 | Pending | [Roadmap](07_IMPLEMENTATION_ROADMAP.md). No application tests executed. |
| Engineering verification | 0 of 34 | [Evidence ledger](09_REQUIREMENT_COVERAGE.md). Planning diagrams await reconciliation with the actual build. |
| Submission verification | 0 of 15 | Final artifacts and demo remain pending. |
| Personal learning | A1 paused | 0 of 9 assessments, 0 of 31 topics and 0 of 43 prerequisite items verified. Reference work gives no assessment credit. |

## Read-only workstation inspection

This snapshot describes tools visible during planning. Global package versions are observations only. Project compatibility remains untested.

| Area | Observation | Implication |
|---|---|---|
| Operating system | 64-bit Windows, 26H2 build 26300, Windows PowerShell 5.1.26100.10248 | Use PowerShell-compatible commands and `npm.cmd`. |
| Python | Python 3.14.8, pip 26.2.1. Active executable `C:\Python314\python.exe` | Create an isolated reference environment during M1. Verify supported versions before pinning. |
| Python package metadata | FastAPI 0.165.1, Pydantic 2.14.4, SQLAlchemy 2.1.10, Psycopg 3.3.10, Uvicorn 0.55.0 | Alembic, requests, pytest and pylint were absent from the active interpreter's distribution list. No imports or compatibility tests assumed. |
| Frontend | Node.js v24.21.0, npm 11.19.0. No project package manifest or dependencies. | Select and lock JavaScript dependencies in M1. ESLint CLI was absent from PATH. |
| PostgreSQL | Windows service `postgresql-x64-19` running. Client `psql` 19.0 in `C:\Program Files\PostgreSQL\19\bin`. Client tools absent from PATH. | Host `pg_isready` reported `localhost:5432` accepting connections. Authentication, database permissions and server version remain unverified. Keep Compose DB internal to avoid port conflict. |
| Docker | CLI 29.8.2 and Compose v5.6.0. Host context `desktop-linux`. Linux engine pipe unavailable on host check. | Engine readiness is pending. Verify Docker Desktop before container tests. No images built or containers launched. |
| Git | Git 2.55.0.windows.5. No workspace repository detected. GitHub CLI absent from PATH. | Repository, remote and GitHub authentication remain unverified. The CLI is optional. |
| Editor | VS Code 1.150.0. Python extension visible. SonarQube for IDE and ESLint extensions not found in the default extension folder. | Check the active editor profile before development. No IDE quality analysis has run. |

The sandbox could not read Docker configuration and initially reported no PostgreSQL response. A permitted read-only host recheck confirmed database readiness and the missing Docker engine pipe. No credentials were inspected.

## Verification record

- The reference directory contained exactly the ten requested Markdown documents. SHA-256 values matched the pre-planning baseline for all three original Markdown files and both A1 practice files.
- Compared the saved documents directly with §§12, 46 and 20. All 26 REST method/path pairs, 34 checklist labels and 15 deliverable names matched in order.
- Checked 34 internal links, consistent Markdown table column counts and balanced code fences. Parsed four example JSON payloads. The three Mermaid diagrams were checked as source only. Visual rendering remains unverified.

## Next decision

Wait for the next development instruction. The proposed first milestone is isolated setup and a working browser-to-database readiness check. Keep the support permission boundary, admin closure, employee registration and elapsed-hour SLA defaults visible during review.

For future updates record date, milestone, feature, requirement IDs, changed paths, commands and actual results, unresolved issues, verification evidence and commit reference. Do not record tokens, passwords or personal data.
