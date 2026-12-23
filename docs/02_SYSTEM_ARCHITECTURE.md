# AssetDesk · System architecture

**Proposal** · One modular FastAPI application, one React client and one PostgreSQL database. A single database transaction can cover custody, ticket history and audit writes. This keeps deployment small and makes rollback testable.

## Runtime and trust boundaries

```mermaid
flowchart LR
    B[Browser] -->|HTTPS and WSS| F[Frontend service]
    F -->|Static React assets| B
    F -->|REST and WebSocket proxy| C[FastAPI controllers]
    C -->|Validated command and principal| S[Application services]
    S --> D[Domain rules]
    S --> R[SQLAlchemy repositories]
    R -->|Psycopg| P[(PostgreSQL)]
    P --> V[(Named data volume)]
    S -->|After commit| H[Connection manager]
    H -->|Scoped events| C
    S -->|Requests adapter| X[Public holiday provider]
    O[Operator] --> U[File utility]
    U --> I[Private input and archive]
    U --> D
```

The frontend serves the Vite build and proxies `/api` to the backend, stripping that prefix. Proxy `/ws/events` with upgrade support. Route ordinary page navigations to the SPA entry point. Use equivalent Vite proxy rules locally. The backend exposes the exact paths in the [contract](04_API_DESIGN.md). The database stays on the internal Compose network. Browser code has no database credentials.

## MVC and application boundaries

| Responsibility | Owner and limits |
|---|---|
| View | React Router pages and JSX components render scoped API data and invoke commands. No SQL or authoritative role decisions. |
| Controller | FastAPI routers validate Pydantic requests, inject request context, choose response schema and status. Central exception handlers translate errors. |
| Model and rules | Domain objects and services enforce state, authorization and SLA policies. A service owns the transaction for one command. |
| Persistence | SQLAlchemy repositories encapsulate queries, filters, row locks, paging and writes. They may flush and never commit independently. |
| Infrastructure | Psycopg, Alembic, logging, WebSocket transport, clock, settings, filesystem and HTTP adapters. Replace time and external boundaries in tests. |

Use synchronous SQLAlchemy and Psycopg with FastAPI synchronous routes for blocking work. Run blocking database checks for async socket handlers in a worker thread with a fresh short-lived session. Hand committed notifications back to the application event loop through a thread-safe bridge. Never share an ORM session across threads or keep a transaction open for a socket.

FastAPI dependencies provide a principal, scoped session factory and services. Load one validated immutable settings instance per process at startup, exposed through a provider. This Singleton avoids configuration drift. Keep user identity, mutable request state and transactions out of it.

## Example write path

```mermaid
sequenceDiagram
    participant E as Employee
    participant API as FastAPI
    participant S as Ticket service
    participant DB as PostgreSQL
    participant WS as Socket manager
    E->>API: Submit title, description and optional asset
    API->>S: Validated command and authenticated actor
    S->>DB: Begin and verify asset custody if supplied
    S->>S: Classify and select SLA target
    S->>DB: Insert ticket, initial history and audit
    alt All required writes succeed
        S->>DB: Commit
        S->>WS: Notify eligible clients
        S-->>API: Saved ticket
        API-->>E: 201 Created
    else Validation or write fails
        S->>DB: Roll back
        S-->>API: Typed failure
        API-->>E: Safe error and request ID
    end
```

A post-commit socket failure is logged independently. A client can refresh the committed state without duplicating the write. Start with one API process and in-process connection tracking. Require shared fan-out and revocation coordination before introducing more workers or replicas.

## Engineering decisions

- **Asset model.** Encapsulate state changes in an Asset base class. Laptop, Monitor, Keyboard, Mouse and Printer implement the same summary and inspection contract with type-specific checks. Compose asset identity and assignment periods. Map a type discriminator to domain objects without duplicating tables.
- **Single responsibility.** Separate the classifier, SLA calculator, assignment policy and audit writer.
- **Open/closed.** Add an ordered classification rule without editing the ticket controller.
- **Liskov substitution.** Run the same custody contract tests on all five asset subclasses.
- **Interface segregation.** A queue reader needs scoped list and detail queries. It does not receive inventory mutation methods.
- **Dependency inversion.** Services consume small repository, clock and holiday provider interfaces where substitution is useful. Inject concrete adapters at the boundary.
- **Python techniques.** Normalize text, match compiled `re` expressions and use dictionaries, functions, comprehensions, `lambda`, `filter`, `map` and `sorted` for small rule sets and projections. Use generator `yield` over bounded database batches for large downloads. Explain memory behavior in the README.
- **Decorators.** `@login_required` and `@admin_required` check the injected principal on protected service entry points. `@log_activity` records successful mutations inside the transaction. `@measure_execution_time` records durations even on failure. Preserve signatures and avoid double logging.
- **Failures.** Use typed domain errors, targeted `try/except`, `else` for success-only work and `finally` for cleanup. Centralize HTTP responses and redact diagnostics as described in [security](06_SECURITY_DESIGN.md).

## Local file processing

An operator-only command uses the `os` module to list approved files, check paths, create directories and archive successful runs. Read UTF-8 comma-delimited text using CSV quoting. Define headers for employee code/name/email, asset tag/type/brand/model/serial/purchase date and ticket code/reporter/title/description. Use independent synthetic samples. Never consume learner files.

Count physical lines, whitespace-separated words and decoded characters including normalized newlines. Parse fields, validate, keep the first valid key and distinguish duplicate and malformed rows. Write clean and rejected files to a unique run directory, append totals to a run log and move the original to an archive after successful output. Leave input recoverable on failure. This utility produces cleaned files. Database writes remain behind authorized services.

## External integration

Fetch public holiday dates for a configured country and year from a free provider selected and checked before M6. Use Python `requests` outside write transactions, a fixed HTTPS origin, bounded connect and read timeouts, schema validation and a short-lived cache. Return an unavailable annotation for invalid content, timeout, connection or HTTP failures. No user or ticket data leaves the system.

## Proposed repository layout

Only the ten planning documents exist at M0.

```text
AssetDesk_Reference/
  docs/                     design, tests, evidence and progress
  backend/
    app/
      main.py               composition and lifecycle
      api/                  HTTP, dependencies and socket endpoints
      schemas/              Pydantic input and response models
      domain/               assets, classification, status and SLA rules
      services/             workflows and transaction boundaries
      models/               SQLAlchemy mappings
      repositories/         scoped persistence and reporting queries
      infrastructure/       settings, database, logging, sockets, files, HTTP
      utils/                decorators, exceptions and generators
    migrations/             Alembic revisions
    tests/                  unit, API and PostgreSQL integration
    alembic.ini
    requirements.txt
    Dockerfile
    .dockerignore
  frontend/
    src/
      app/                  router, shell and session
      components/ui/        shadcn/ui primitives
      components/shared/    tables, forms, feedback and timelines
      features/             pages and domain components
      hooks/                reusable React hooks
      services/             REST and WebSocket clients
      utils/                pure helpers
    tests/
    components.json
    package.json
    package-lock.json
    Dockerfile
    .dockerignore
  data/samples/             synthetic fixtures only
  .env.example
  .gitignore
  docker-compose.yml
  README.md
```

Compose starts the database with a named volume and readiness check. A single migration step must succeed before the backend accepts traffic. Frontend serves the production build and forwards API requests. Support `docker compose up --build` and `docker compose down` without host Python. Test persistence across recreation. Document equivalent native PowerShell startup.
