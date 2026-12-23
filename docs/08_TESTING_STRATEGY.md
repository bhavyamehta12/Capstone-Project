# AssetDesk · Testing and acceptance

**Status** · Planned tests only. Each implemented feature must record execution evidence in [progress](10_PROGRESS.md). Documentation checks do not count as application tests.

## Test boundaries

- Pytest unit tests exercise isolated policies with deterministic clocks, simple fixtures and controlled dependencies. Deliver at least 20 distinct meaningful unit tests. The target below is 30 before integration coverage.
- API tests exercise FastAPI dependencies, Pydantic response filtering, cookies, CSRF, status codes and OpenAPI. Use real PostgreSQL in isolated QA for database behavior. A substitute database cannot verify the proposed partial indexes or locking.
- Use disposable, synthetic QA data for ADMIN, two SUPPORT users, two EMPLOYEE users, one inactive account, all asset types, empty cohorts, near-deadline cases and an expired session. Never load production credentials or personal practice files.
- Test JSX workflows with a free JavaScript component runner and browser automation selected during setup. Include manual keyboard and responsive checks. Keep mocks limited to tests. Demonstrate critical flows against the deployed API and database.

## Minimum unit test design

Each numbered range denotes independent test cases.

| IDs | Area | Cases |
|---|---|---|
| U01–U04 | User and identity | Normalize email, reject empty name, deny self-selected privilege, reject expired session |
| U05–U10 | Assets | Reject unsupported type, assign available device, reject second assignment, return active device, reject return with no holder, prevent retirement reversal |
| U11–U16 | Ticket rules | Reject empty title, create OPEN case, map laptop startup to Hardware/HIGH, resolve competing rule matches, apply fallback, reject illegal close |
| U17–U21 | SLA | HIGH deadline at four hours, equality is due, overdue by one second, freeze at resolution, empty mean has no value |
| U22–U25 | File processing | Count lines/words/characters, keep first valid key, classify malformed row, preserve input after archive error |
| U26–U30 | HTTP adapter | Valid holiday response, invalid JSON or schema, timeout, connection failure, HTTP error |

Extend with direct custom exception and decorator tests, denied operations, mirrored subclass tests, config errors, reassignment, comment visibility, priority recalculation, CSV safety, mixed valid inputs and cancellation cleanup. Integration and browser tests are additional to the unit minimum.

## Acceptance scenarios

| ID | Test and expected evidence | Traces |
|---|---|---|
| T01 | Exercise all 26 method/path combinations and extra operations with valid and invalid input. Compare OpenAPI, response schemas, list bounds, request IDs and safe errors. | R01–R26, N01 |
| T02 | Register, login, reload, edit profile, change password and logout. Reject forged role, missing CSRF, stale cookie, inactive identity, last-admin removal and unauthorized API call. | F01–F02 |
| T03 | Compete for one asset in two sessions. Exactly one assignment commits. A stale transfer returns 409. Inject a failure after closing a previous assignment and confirm original custody remains. | F03–F04, N02 |
| T04 | Create a ticket for a held device. Fail its history or audit insert and verify no partial records or live event. Reject another employee's device. Verify success creates one of each record. | F05–F06 |
| T05 | Admin routes to S1, S1 starts and comments, admin reroutes to S2. S1 immediately loses ticket and reporter equipment access. S2 resolves and admin closes. Verify order, actor and timestamps. | F07–F08 |
| T06 | Freeze UTC clock at 10:00, create HIGH, expect 14:00 deadline and 30 minutes remaining at 13:30. Change target before resolution and test rollover, equality, breach and resolved averages across time zones. | F09 |
| T07 | Compare dashboards, filtered lists, grouped reports and CSV against known SQL counts including zeros. Inspect first and last rows and memory with 10,000 and 100,000 rows. Require bounded batches, early first output and no complete dataset held in memory. | F10, N03 |
| T08 | Read audit records as admin only. Search captured logs, responses, image and browser build for injected secret markers. Confirm failure logs are redacted and successful mutations have one audit event. | F11, N01 |
| T09 | Open multiple sessions across roles. Check authorized post-commit updates, unauthorized origin rejection, no leaks on reroute, revocation, malformed and oversized messages, reconnect reconciliation and connection count returning to baseline. | F12 |
| T10 | Process all three files, verify counts, first valid key, output, appended summary, rerun and archive. Simulate missing, denied and invalid inputs. Check recoverability and path containment. | F13 |
| T11 | Execute a live public-data smoke test when available, separately inject all five provider outcomes and verify unchanged SLA calculations and usable reports. | F14 |
| T12 | Run native and Docker startup, migrate an empty QA database and populated copy, restart services without deleting the volume, restore a backup and verify committed records. Refuse QA resets on other profiles. | N02, N06 |
| T13 | Verify each role at 360, 768 and 1440 px with keyboard and pointer. Check focus, text contrast, labels, feedback states, sorting, pagination, filters, deep links, duplicate submits, countdown and all buttons. | N05 |
| T14 | Review PEP 8, type hints, docs, SOLID boundaries and JS-only source. Record ESLint, Pylint, frontend build, SonarQube for IDE issues and fixes, Git history and submission rehearsal. | N04, N07 |

## Evidence and release gate

From the future backend environment use `python -m pytest` and `pylint app/`. From frontend use `npm.cmd run lint`, the configured test script and `npm.cmd run build`. At repository root verify `docker compose up --build` and `docker compose down`. Record working directory, profile, revision, command, exit status, totals, failures, skips and corrective reruns. Record browser, IDE and manual findings separately.

Do not mark an item complete based on a plan, a fixture alone or a skipped test. Release requires passing critical workflows, no unresolved access or integrity failures, investigated lint and IDE findings, evidence for every engineering item and separately verified submission materials.
