---
marp: true
theme: default
paginate: true
---

# AssetDesk
### IT asset and support ticket management

From an assigned laptop to a documented resolution

AI-assisted reference build · Local demonstration

<!-- Explain the scope. Each identity has its own login and permitted workflow. -->

---

## Three questions guide the product

- **Employee** · What do I have and who is helping me?
- **Support** · Which ticket needs attention next?
- **Admin** · Which equipment or case needs a decision?

<!-- Show Priya's equipment, the support queue and the admin metrics. Keep each browser profile separate. -->

---

## One service owns each change

React and JSX → FastAPI → service policy → SQLAlchemy → PostgreSQL

- Pydantic validates the request.
- The service verifies permission and coordinates writes.
- The repository reads and locks the relevant rows.
- Only committed changes can trigger a live update.

<!-- Use the architecture diagram in README.md. Explain why a single API process is sufficient for this reference. -->

---

## One active holder per asset

**LAP-1023** · Dell Latitude 5440 · Priya Sharma

- Assignment periods preserve custody.
- A partial unique index rejects two simultaneous open assignments.
- A row lock and expected version protect transfer and return.

<!-- Show assignment with a spare. The concurrency test uses two QA admin identities. Point to the one winner and the 409 result. -->

---

## From text to service level

“My laptop is not starting” → Hardware → HIGH

The service level shows whether the request is within target, met or breached.

A reason accompanies every match. Classification runs locally.

---

## A ticket has an explicit lifecycle

OPEN → ASSIGNED → IN_PROGRESS → RESOLVED → CLOSED

- Admin routes the issue.
- The assigned agent starts work and records a resolution.
- The owner or admin confirms closure.

<!-- Resolve in Support. Let the live update reach Priya before closing. Verify the second employee sees no private event. -->

---

## Failure is part of the design

- Audit failure rolls back the entire ticket creation.
- Role and scope checks apply to HTTP and WebSockets.
- Disconnected clients reconnect and fetch permitted records.
- Provider outages leave issue reporting available.

<!-- Show test_rollback and the role checks. Explain that an export uses a generator to bound memory. -->

---

## Evidence and limits

- Live database-backed dashboards and matching CSV exports
- Reversible migrations and Docker volume persistence
- Automated checks and editable handoff documentation

One backend worker · No public deployment · Independent assessment remains separate

<!-- Finish on docs/PROGRESS.md. State the actual outstanding IDE, GitHub and live demonstration status. -->
