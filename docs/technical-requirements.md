# Order Management API: Technical Requirements

> **Document status:** Initial version, created during repository setup, before any application code exists.
> This document specifies approved technical requirements and standards. It does not describe implemented functionality.
> The verification status of every technical requirement is **Planned**, with one partial exception noted at TR-SEC-001. Nothing has been installed, built, executed or tested.

## 1. Purpose

This document consolidates the approved technical requirements and engineering standards of the Order Management API for Phase 1. It defines:

- The technology stack and dependency management rules.
- Requirements for the database, money handling, transactions, configuration, logging, testing, code quality, containers, continuous integration, security and cross-platform support.
- The release quality gates.

It states **how the system must be built and verified**, at requirement level. Component design and class responsibilities belong in `docs/architecture.md`.

## 2. Scope and Document Relationships

| Document | Role | Status |
|---|---|---|
| `docs/project-context.md` | Business context, scope and methodology | Exists |
| `docs/decisions.md` | The 66 approved engineering decisions (`DEC-nnn`) | Exists |
| `docs/functional-requirements.md` | Functional requirements, business rules, API contracts and acceptance scenarios | Exists |
| `docs/technical-requirements.md` | This document | This document |
| `docs/architecture.md` | Component design, dependency diagrams, class responsibilities, database mapping | Planned, **not yet created** |

Rules for using this document:

- Decisions are referenced by identifier. Their rationale is not repeated here.
- Functional contracts are referenced, not duplicated.
- Thirteen functional API contract questions (Q1 to Q13 in `docs/functional-requirements.md`, section 17.4) remain **open**. This document does not resolve them. See section 21.3.
- Proposed implementation details are labelled as proposals. They are not approved requirements.

## 3. Technical Requirement Identification Standards

| Item | Format |
|---|---|
| Technical requirement | `TR-<group>-nnn` |
| Engineering decision | `DEC-nnn` |
| Functional requirement | `FR-<group>-nnn` |
| Business rule | `BR-nn` |

| Group | Area | Requirements |
|---|---|---:|
| DEP | Dependency management | 7 |
| DB | Database and migrations | 10 |
| MNY | Monetary data representation | 7 |
| TRX | Transactions and concurrency | 8 |
| CFG | Configuration | 7 |
| LOG | Logging | 8 |
| TST | Testing | 10 |
| DCK | Docker | 12 |
| SEC | Security | 10 |
| **Total** | | **79** |

Conventions:

- Identifiers are permanent and are never reused or renumbered (section 23).
- Additional standards in this document that carry no `TR` identifier are approved standards. They are not new numbered requirements.
- Verification status **Planned** means verification is intended and has not been carried out.
- Verification methods used: unit test, integration test, static analysis, configuration inspection, repository inspection, migration test, concurrency test, container smoke test, CI verification and security audit.
- Identifiers repeated in the traceability matrix are references, not new records.

## 4. Technology Stack

| Category | Technology |
|---|---|
| Programming language | Python 3.14 |
| API framework | FastAPI |
| ASGI server | Uvicorn |
| Data validation | Pydantic v2 |
| Configuration validation | Pydantic Settings |
| Configuration format | YAML |
| ORM | SQLAlchemy 2.0 |
| Database | SQLite |
| Database migrations | Alembic |
| Dependency management | uv |
| Unit testing | Pytest |
| Integration testing | Pytest and HTTPX |
| Coverage analysis | pytest-cov |
| Linting and formatting | Ruff |
| Static type checking | mypy |
| Logging | Python standard logging |
| Containerization | Docker |
| Container management | Docker Compose |
| Version control | Git |
| Remote repository | GitHub |
| Continuous Integration | GitHub Actions |
| API documentation | OpenAPI, Swagger UI and ReDoc |

Python 3.14 is the selected **target** runtime (DEC-026). Compatibility with every selected package must be validated during environment setup. Neither Python 3.14 nor the dependency stack has been installed or tested. Exact package versions are not selected in this document.

## 5. Dependency Management

### 5.1. Required Dependency Files

- `pyproject.toml`
- `uv.lock`
- `.python-version`

The local virtual environment must not be committed. A separately maintained `requirements.txt` is not used.

### 5.2. Runtime Dependencies

| Package | Responsibility |
|---|---|
| fastapi | REST API framework |
| uvicorn | ASGI application server |
| pydantic | Data validation |
| pydantic-settings | Settings validation |
| email-validator | Email validation |
| sqlalchemy | ORM and persistence |
| alembic | Schema migrations |
| pyyaml | YAML configuration |

### 5.3. Development Dependencies

| Package | Responsibility |
|---|---|
| pytest | Automated testing |
| pytest-cov | Coverage measurement |
| httpx | HTTP testing |
| ruff | Linting and formatting |
| mypy | Static type checking |
| types-PyYAML | YAML type definitions |

The dependency security audit tool has **not yet been selected**. No additional package may be introduced without approval.

### 5.4. Technical Requirements

| ID | Requirement |
|---|---|
| TR-DEP-001 | Use uv for dependency management. |
| TR-DEP-002 | Declare dependencies in `pyproject.toml`. |
| TR-DEP-003 | Commit `uv.lock` to GitHub. |
| TR-DEP-004 | Separate runtime and development dependencies. |
| TR-DEP-005 | Do not commit the virtual environment. |
| TR-DEP-006 | Validate lockfile consistency before every release. |
| TR-DEP-007 | Use the same resolved dependency versions locally and in Docker. |

### 5.5. Intended Commands

These commands show the intended workflow. They have not been executed.

```powershell
uv sync --locked
uv lock --check
uv run --locked pytest
```

## 6. Execution Model

The following run synchronously (DEC-028):

- FastAPI business endpoint handlers
- Application Services
- Repository operations
- SQLAlchemy Sessions
- SQLite persistence operations

A synchronous handler does not mean the server handles one request at a time. The ASGI server can accept and process several requests concurrently, and FastAPI typically runs synchronous handlers in worker threads. Two requests can therefore reach the same data at the same time. Concurrency and transaction isolation must still be designed and tested (section 9).

Asynchronous database infrastructure is not introduced. Framework lifecycle and middleware mechanisms may follow FastAPI and ASGI requirements without changing the synchronous business execution model.

## 7. Database and Migration Requirements

### 7.1. Database Selection

- Persistent, file-based SQLite storage.
- Intended development database path: `data/order_management.db`.
- SQLAlchemy 2.0 ORM for persistence and Alembic for migrations (DEC-029, DEC-030, DEC-031).

### 7.2. Technical Requirements

| ID | Requirement |
|---|---|
| TR-DB-001 | Use SQLite for Phase 1. |
| TR-DB-002 | Use SQLAlchemy 2.0 ORM. |
| TR-DB-003 | Manage database schemas through Alembic. |
| TR-DB-004 | Enable foreign key enforcement on every database connection. |
| TR-DB-005 | Apply database-level integrity constraints. |
| TR-DB-006 | Create indexes for relevant foreign keys and lookup fields. |
| TR-DB-007 | Use separate databases for development and testing. |
| TR-DB-008 | Do not commit generated database files. |
| TR-DB-009 | Persist database data across Docker container restarts. |
| TR-DB-010 | Use parameterized database operations. |

### 7.3. Database Integrity

Approved constraints:

- Unique normalized customer email.
- Positive product price.
- Valid order status.
- Non-negative order total.
- Valid customer foreign key.
- Valid order and product foreign keys for order items.
- Positive order item quantities and captured prices.
- Composite uniqueness of order ID and product ID.

Approved referential deletion policies:

| Relationship | Policy |
|---|---|
| Customer to Order | Restrict |
| Product to OrderItem | Restrict |
| Order to OrderItem | Cascade |

Further rules:

- Cascade deletion must be protected by application-level validation that allows deletion only for draft orders.
- Foreign key enforcement must also apply to connections used for schema migrations.
- Cross-row invariants, including aggregate total consistency and maximum order size, are protected by domain behaviour and transaction boundaries.
- Database models, DDL and migration files are out of scope here. Detailed mapping and ORM design belong in `docs/architecture.md`.

### 7.4. Database Limitations

SQLite has limited concurrent write capacity: it allows one writer at a time. The architecture supports future database replacement through persistence abstractions (DEC-052, DEC-053). This does not mean that moving to another database, such as PostgreSQL, would require no changes.

## 8. Monetary Data Representation

### 8.1. Approved Monetary Architecture

| Layer | Representation | Example |
|---|---|---|
| API | Decimal string | `"1250.99"` |
| Domain | Python Decimal | `Decimal("1250.99")` |
| Database | Integer minor currency units | `125099` |

```mermaid
flowchart LR
    A["API: decimal string<br/>1250.99"] -->|"parse and validate"| B["Domain: Decimal<br/>Decimal 1250.99"]
    B -->|"convert to minor units"| C["Database: integer<br/>125099"]
    C -->|"convert from minor units"| B
    B -->|"serialize with two decimals"| A
```

### 8.2. Approved Safety Limits

| Constraint | Value |
|---|---|
| Currency | TRY |
| Minimum product price | 0.01 TRY |
| Maximum product price | 999999.99 TRY |
| Decimal precision | 2 decimal places |
| Minimum item quantity | 1 |
| Maximum item quantity | 10000 |
| Maximum distinct items per order | 100 |

Configuration may reduce the applicable upper limits but must not exceed these hard safety boundaries (DEC-047). The behaviour for already persisted records when a configured limit is later reduced has not been defined. It is an open technical question (OT-1, section 21.2).

### 8.3. Maximum Monetary Values

| Quantity | Major units (TRY) | Minor units |
|---|---|---:|
| Maximum product price | 999,999.99 | 99,999,999 |
| Maximum single item subtotal (price x 10,000) | 9,999,999,900.00 | 999,999,990,000 |
| Maximum theoretical order total (100 items) | 999,999,990,000.00 | 99,999,999,000,000 |

SQLite maximum signed 64-bit integer: 9,223,372,036,854,775,807.

The largest approved value, 99,999,999,000,000, is about 1.0 x 10^14. The integer limit is about 9.2 x 10^18, which is roughly 92,000 times larger. **Every approved monetary value fits within SQLite's integer range.** These figures were computed with exact integer and decimal arithmetic, not floating point.

### 8.4. Technical Requirements

| ID | Requirement |
|---|---|
| TR-MNY-001 | Use Decimal for domain calculations. |
| TR-MNY-002 | Store money as integer minor currency units. |
| TR-MNY-003 | Never convert money through binary floating-point values. |
| TR-MNY-004 | Serialize monetary values with exactly two decimal places. |
| TR-MNY-005 | Reject invalid monetary precision instead of silently rounding. |
| TR-MNY-006 | Preserve historical product prices in order items. |
| TR-MNY-007 | Validate monetary and quantity limits at relevant layers. |

Related decisions: DEC-007, DEC-011, DEC-017, DEC-022, DEC-032, DEC-033 and DEC-047. Conversion functions are not specified here.

## 9. Transaction Management and Concurrency

### 9.1. Approved Transaction Strategy

- The Unit of Work Pattern is used (DEC-054).
- Each Unit of Work owns one SQLAlchemy Session.
- All repositories in the same business operation share that Session.
- The Application Service decides when an operation is ready to commit (DEC-055).
- Repositories never commit on their own.
- Unfinished or failed work is rolled back.
- A successful API response is never returned before the database commit succeeds.

```mermaid
sequenceDiagram
    participant C as Client
    participant A as API Layer
    participant S as Application Service
    participant U as Unit of Work
    participant R as Repositories
    participant D as SQLite
    C->>A: Write request
    A->>S: Invoke use case
    S->>U: Open Unit of Work with one Session
    U->>D: Begin write transaction (proposed BEGIN IMMEDIATE)
    S->>R: Read state that controls validity
    R->>D: Read within the same Session
    S->>S: Apply domain behaviour
    S->>R: Persist changes
    alt all steps succeed
        S->>U: Commit explicitly
        U->>D: Commit
        D-->>U: Commit succeeded
        S-->>A: Result
        A-->>C: Success response
    else failure or no commit
        U->>D: Roll back
        A-->>C: Error response (503 for a temporary lock failure)
    end
    Note over U,D: Mechanism subject to implementation and concurrency testing
```

### 9.2. SQLite Transaction Modes

Approved architectural strategy (DEC-034, DEC-061, status unchanged):

- Explicit read transactions use `BEGIN`.
- Immediate write transactions use `BEGIN IMMEDIATE`.
- A write transaction begins **before** reading business state that controls whether a modification is valid.
- Transactions stay short.
- No external network call occurs while a write transaction is held.
- Database lock waiting is controlled.
- Recognized temporary lock failures may return HTTP 503 with `DATABASE_TEMPORARILY_UNAVAILABLE`.

The exact SQLAlchemy transaction-event configuration is **not implemented** and remains subject to implementation and concurrency testing.

### 9.3. Technical Requirements

| ID | Requirement |
|---|---|
| TR-TRX-001 | Use explicit transaction boundaries. |
| TR-TRX-002 | Use an independent SQLAlchemy Session for each Unit of Work. |
| TR-TRX-003 | Do not share sessions between concurrent requests. |
| TR-TRX-004 | Do not commit transactions independently inside repositories. |
| TR-TRX-005 | Roll back failed business operations. |
| TR-TRX-006 | Protect order state transitions against concurrent modification. |
| TR-TRX-007 | Handle database lock conflicts safely. |
| TR-TRX-008 | Verify transaction behaviour using independent database connections. |

### 9.4. Planned Concurrency Validation

These are planned validation scenarios that support existing requirements. They are not new business features or numbered acceptance criteria.

- Concurrent order confirmation and item creation.
- Concurrent modifications of the same order.
- Concurrent duplicate email creation.
- Concurrent duplicate product insertion into an order.
- Transaction rollback.
- Temporary database lock failures.

## 10. Configuration Management

### 10.1. Configuration Files

| File | Responsibility | Git policy |
|---|---|---|
| `config/settings.yaml` | Shared project defaults | Track |
| `config/settings.local.yaml` | Local overrides | Ignore |
| `.env.example` | Example environment variables | Track |
| `.env` | Local environment variables | Ignore |

### 10.2. Configuration Precedence

Highest to lowest priority (DEC-035):

1. Environment variables
2. `.env`
3. `config/settings.local.yaml`
4. `config/settings.yaml`

```mermaid
flowchart TB
    A["1. Environment variables<br/>highest priority"] -->|"falls back to"| B["2. .env"]
    B -->|"falls back to"| C["3. config/settings.local.yaml"]
    C -->|"falls back to"| D["4. config/settings.yaml<br/>lowest priority"]
    D --> E["Effective configuration validated with Pydantic Settings<br/>invalid required values stop startup"]
```

### 10.3. Proposed Configuration Contract

This YAML is a **documentation example**. It is not an existing configuration file, and its values are not a decision to use these exact keys.

```yaml
application:
  name: "Order Management API"
  version: "1.0.0"
  environment: "development"
  debug: false

server:
  host: "127.0.0.1"
  port: 8000

database:
  url: "sqlite:///./data/order_management.db"
  echo: false
  busy_timeout_ms: 5000

logging:
  level: "INFO"
  format: "text"

api:
  prefix: "/api/v1"
  pagination:
    default_limit: 50
    max_limit: 100

business:
  currency: "TRY"
  max_product_price: "999999.99"
  max_item_quantity: 10000
  max_items_per_order: 100
```

The configuration-loading mechanism, nested override syntax and merge behaviour will be finalized during implementation. No configuration semantics beyond the above are defined here.

### 10.4. Technical Requirements

| ID | Requirement |
|---|---|
| TR-CFG-001 | Use YAML for shared application configuration. |
| TR-CFG-002 | Support local configuration overrides. |
| TR-CFG-003 | Support environment variable overrides. |
| TR-CFG-004 | Validate configuration using Pydantic Settings. |
| TR-CFG-005 | Fail during startup when required configuration is invalid. |
| TR-CFG-006 | Do not hardcode environment-specific paths or credentials. |
| TR-CFG-007 | Keep confidential configuration outside Git. |

## 11. API Technical Standards

API endpoints, fields and examples are defined in `docs/functional-requirements.md` and are not repeated here.

| Standard | Requirement |
|---|---|
| Business API prefix | `/api/v1` |
| Request format | JSON |
| Business response format | JSON |
| Resource IDs | Positive integers |
| Field naming | snake_case |
| Timestamp representation | ISO 8601 |
| Timezone | UTC |
| Money representation | Decimal strings |
| Unknown request fields | Rejected |
| Calculated fields | System-controlled |
| Pagination | Offset-based |
| Default limit | 50 |
| Maximum limit | 100 |
| Collection ordering | ID ascending |

Additional approved standards:

- HTTP DELETE returns 204 without a response body.
- PUT represents full updates of writable fields.
- PATCH is outside the current endpoint inventory.
- Centralized error responses are consistent.
- Required HTTP response headers are preserved.
- Internal exceptions, SQL statements and stack traces are never exposed.
- Temporary database lock failures use `DATABASE_TEMPORARILY_UNAVAILABLE` and HTTP 503.
- The health endpoint is `/health` and represents application liveness.

Open functional contract questions are not resolved here. This document introduces no error codes and defines no behaviour for optional PUT fields, validation detail structures, order collection representations or timestamp update semantics.

## 12. Logging and Observability

Python's standard `logging` module is used, with a centralized configuration. The approved logging elements are:

- UTC timestamps.
- Request correlation IDs.
- Configurable logging levels.
- Records of important business operations.
- Records of operational failures and internal exceptions.
- Container-friendly standard output.
- Protection of credentials and sensitive request data.

| Level | Responsibility |
|---|---|
| DEBUG | Detailed diagnostic information for development |
| INFO | Normal operation and important business events |
| WARNING | Unexpected or notable situations that do not stop an operation |
| ERROR | An operation failed |
| CRITICAL | A failure that threatens the application's ability to continue |

| ID | Requirement |
|---|---|
| TR-LOG-001 | Use centralized logging configuration. |
| TR-LOG-002 | Include UTC timestamps. |
| TR-LOG-003 | Include request correlation IDs. |
| TR-LOG-004 | Record important business operations and failures. |
| TR-LOG-005 | Record unexpected exceptions internally. |
| TR-LOG-006 | Never log credentials or sensitive request bodies. |
| TR-LOG-007 | Make logging levels configurable. |
| TR-LOG-008 | Support container-friendly standard output logging. |

No external observability infrastructure or logging dependency is introduced.

## 13. Testing Strategy

### 13.1. Testing Categories

| Category | Responsibility |
|---|---|
| Domain Unit Tests | Domain behaviour and invariants |
| Application Unit Tests | Service orchestration |
| Repository Integration Tests | Database persistence and repository contracts |
| API Integration Tests | HTTP contracts and error responses |
| Transaction Tests | Atomicity and rollback |
| Concurrency Tests | Concurrent operations and state protection |
| Migration Tests | Database schema migration |
| Smoke Tests | Startup, health and container execution |

Proposed test directory structure. It is a proposal, and no directory has been created.

```text
tests/
├── unit/
│   ├── domain/
│   └── application/
├── integration/
│   ├── api/
│   ├── repositories/
│   ├── transactions/
│   └── migrations/
├── smoke/
├── fixtures/
└── conftest.py
```

### 13.2. Coverage Requirements

| Metric | Minimum target |
|---|---:|
| Overall application line coverage | 85% |
| Domain layer line coverage | 90% |
| Application layer line coverage | 90% |
| Critical business rule verification | All applicable rules |
| Existing functional acceptance scenarios | 51 out of 51 |

- Branch coverage is measured. No numerical branch-coverage threshold is approved.
- Code coverage and requirements coverage are different metrics. Executed lines do not prove that a requirement is verified, and a verified requirement does not guarantee executed lines.
- The 51 acceptance scenarios are a baseline, not the complete test suite. Additional tests must cover functional requirements without scenarios, partially covered requirements and technical requirements (see `docs/functional-requirements.md`, section 16.6).
- Repeatable synthetic seed-data operations are required (DEC-045).
- No test has been written or run, and no target has been achieved.

### 13.3. Technical Requirements

| ID | Requirement |
|---|---|
| TR-TST-001 | Use Pytest as the primary testing framework. |
| TR-TST-002 | Keep domain unit tests independent of the database. |
| TR-TST-003 | Use temporary SQLite databases for integration tests. |
| TR-TST-004 | Never execute tests against the development database. |
| TR-TST-005 | Use deterministic synthetic test data. |
| TR-TST-006 | Cover all 51 previously defined functional acceptance scenarios. |
| TR-TST-007 | Verify transaction rollback behaviour. |
| TR-TST-008 | Verify concurrent order operations. |
| TR-TST-009 | Measure line and branch coverage. |
| TR-TST-010 | Require all tests to pass before release. |

## 14. Static Code Quality

Ruff provides linting and formatting, and mypy provides static type checking. Their configuration is kept in `pyproject.toml` (DEC-040, DEC-041). No Ruff rule sets or mypy flags are selected here.

Intended commands, not executed:

```powershell
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy app
```

Approved coding standards:

- Follow PEP 8 naming conventions.
- Use a maximum line length of 100 characters.
- Use type hints in application code, including return type annotations.
- Document public classes, and public methods where behaviour requires explanation.
- Avoid wildcard imports, bare `except` statements, mutable default arguments and unjustified `Any`.
- Avoid unnecessary inheritance and prefer composition (DEC-004).
- Keep business logic and database operations out of API routers.
- Keep FastAPI, Pydantic and SQLAlchemy dependencies out of the Domain Layer (DEC-051).
- Preserve the inward architectural dependency rules (DEC-050).

## 15. Docker and Containerization

### 15.1. Required Files

`Dockerfile`, `compose.yaml` and `.dockerignore`. They will be created in later implementation steps and do not exist yet.

### 15.2. Container Architecture

The application runs inside a container. SQLite data lives in a persistent named Docker volume. The host port binds to localhost by default, while the application listens on a container interface so that Docker port forwarding can reach it. These are two different things: the **internal** listening interface of the container and the **external** exposure on the host.

```mermaid
flowchart LR
    subgraph HOST["Host"]
        H["Local client<br/>localhost:8000"]
        V[("Named Docker volume<br/>SQLite data")]
    end
    subgraph CTR["Container, non-root user"]
        P["Port 8000<br/>container interface"]
        APP["Order Management API"]
        DB["Database directory"]
    end
    H -->|"host port bound to localhost"| P
    P --> APP
    APP --> DB
    DB --- V
```

### 15.3. Technical Requirements

| ID | Requirement |
|---|---|
| TR-DCK-001 | Use an official Python base image. |
| TR-DCK-002 | Use a tested and pinned Python image version. |
| TR-DCK-003 | Use uv and the existing lockfile. |
| TR-DCK-004 | Exclude development dependencies from the runtime image. |
| TR-DCK-005 | Run the application as a non-root user. |
| TR-DCK-006 | Persist SQLite data using a named volume. |
| TR-DCK-007 | Configure a container health check. |
| TR-DCK-008 | Expose port 8000 and bind the host port to localhost by default. |
| TR-DCK-009 | Do not copy `.env` or local override files into the image. |
| TR-DCK-010 | Support a single-command application startup. |
| TR-DCK-011 | Apply database migrations before serving requests. |
| TR-DCK-012 | Verify functional parity between local and container environments. |

Additional rules:

- The non-root runtime user must have write access to the persistent database directory.
- If migrations fail, startup must not continue as if the database were ready.
- Exact image tags, digests and startup scripts are not selected here.

### 15.4. Intended Execution Commands

Not executed. They describe the workflow after implementation.

Local:

```powershell
uv run --locked uvicorn app.main:app
```

Docker:

```powershell
docker compose up --build
```

## 16. Continuous Integration

GitHub Actions provides independent CI quality checks (DEC-043). The intended workflow file is `.github/workflows/ci.yaml`. It does not exist yet.

Planned checks, in order:

1. Python and uv environment setup
2. Dependency lockfile validation
3. Ruff linting
4. Ruff formatting validation
5. mypy type checking
6. Pytest execution
7. Coverage validation
8. Database migration validation
9. Dependency security audit
10. Docker build
11. Container smoke test

```mermaid
flowchart LR
    S1["Environment setup"] --> S2["Lockfile check"]
    S2 --> S3["Ruff lint"]
    S3 --> S4["Ruff format check"]
    S4 --> S5["mypy"]
    S5 --> S6["Pytest"]
    S6 --> S7["Coverage"]
    S7 --> S8["Migrations"]
    S8 --> S9["Dependency audit"]
    S9 --> S10["Docker build"]
    S10 --> S11["Container smoke test"]
    S11 --> G{"All mandatory checks passed?"}
    G -->|"Yes"| OK["Release checks satisfied"]
    G -->|"No"| F["CI fails"]
```

- CI must fail when a mandatory release check fails.
- Claude Code Hooks introduced in Phase 2 complement CI and never replace it.
- GitHub Actions versions and the dependency audit package are not selected here.
- No workflow has been configured or executed.

## 17. Security Requirements

The GitHub repository is public. The application is intended for controlled demonstrations, local development and education. Authentication and authorization are outside Phase 1, so the application **must not be described as a production-ready public API**.

| ID | Requirement |
|---|---|
| TR-SEC-001 | Create `.gitignore` before the first commit. |
| TR-SEC-002 | Do not commit credentials or API keys. |
| TR-SEC-003 | Use synthetic customer and product data. |
| TR-SEC-004 | Validate all external API inputs. |
| TR-SEC-005 | Use parameterized SQL operations. |
| TR-SEC-006 | Do not expose internal exception details. |
| TR-SEC-007 | Do not enable unrestricted CORS. |
| TR-SEC-008 | Disable debug mode by default. |
| TR-SEC-009 | Execute dependency security checks before release. |
| TR-SEC-010 | Verify Git commit identity before the first commit. |

A `.gitignore` file reduces accidental exposure of secrets, but it does not replace repository review or secret detection. No authentication, authorization or new security infrastructure is introduced.

## 18. Development Environment Compatibility

| Environment | Requirement |
|---|---|
| Windows 11 | Required |
| Linux | Required |
| macOS | Target compatibility |
| PowerShell | Supported |
| Bash | Supported |
| Visual Studio Code | Recommended |
| Docker Desktop / Docker Engine | Supported |

Cross-platform standards:

- Use `pathlib` for file system operations.
- Avoid hardcoded absolute paths.
- Use UTF-8.
- Avoid operating-system-specific business logic.
- Minimize shell-dependent scripts.
- Support environment-based configuration.

Windows and Linux execution must be validated before release. macOS compatibility is a target and is **unverified**.

## 19. Technical Requirements Traceability Matrix

All 79 technical requirements are listed. "Cross-cutting" means the requirement has no direct functional requirement or business rule. Every verification status is **Planned**, except where noted for TR-SEC-001.

| Technical Requirement | Related Decisions | Related FR or BR | Verification Method | Verification Status |
|---|---|---|---|---|
| TR-DEP-001 | DEC-027 | Cross-cutting | Repository inspection | Planned |
| TR-DEP-002 | DEC-027 | Cross-cutting | Repository inspection | Planned |
| TR-DEP-003 | DEC-027 | Cross-cutting | Repository inspection | Planned |
| TR-DEP-004 | DEC-027 | Cross-cutting | Repository inspection | Planned |
| TR-DEP-005 | DEC-027 | Cross-cutting | Repository inspection | Planned |
| TR-DEP-006 | DEC-027, DEC-048 | Cross-cutting | CI verification | Planned |
| TR-DEP-007 | DEC-027, DEC-042 | Cross-cutting | Container smoke test, CI verification | Planned |
| TR-DB-001 | DEC-030 | Cross-cutting | Configuration inspection | Planned |
| TR-DB-002 | DEC-029 | Cross-cutting | Repository inspection | Planned |
| TR-DB-003 | DEC-031, DEC-048 | Cross-cutting | Migration test | Planned |
| TR-DB-004 | DEC-030, DEC-031 | BR-03, BR-10 | Integration test, migration test | Planned |
| TR-DB-005 | DEC-030, DEC-044, DEC-047 | BR-01, BR-02, BR-05 | Integration test, migration test | Planned |
| TR-DB-006 | DEC-030 | Cross-cutting | Migration test | Planned |
| TR-DB-007 | DEC-045 | Cross-cutting | Configuration inspection, integration test | Planned |
| TR-DB-008 | DEC-030 | Cross-cutting | Repository inspection | Planned |
| TR-DB-009 | DEC-042 | Cross-cutting | Container smoke test | Planned |
| TR-DB-010 | DEC-029 | Cross-cutting | Repository inspection | Planned |
| TR-MNY-001 | DEC-011, DEC-033 | FR-MNY-001, BR-07, BR-08 | Unit test | Planned |
| TR-MNY-002 | DEC-032 | Cross-cutting | Integration test | Planned |
| TR-MNY-003 | DEC-011, DEC-033 | FR-MNY-002 | Unit test, repository inspection | Planned |
| TR-MNY-004 | DEC-022 | Cross-cutting | Integration test | Planned |
| TR-MNY-005 | DEC-022, DEC-047 | FR-PRD-001, BR-02 | Integration test | Planned |
| TR-MNY-006 | DEC-007, DEC-017 | FR-MNY-003, FR-ITM-006, BR-06, BR-15 | Unit test, integration test | Planned |
| TR-MNY-007 | DEC-047 | FR-PRD-001, FR-ITM-001, BR-02, BR-05 | Unit test, integration test | Planned |
| TR-TRX-001 | DEC-021, DEC-054, DEC-055 | FR-TRX-001, BR-11 | Integration test | Planned |
| TR-TRX-002 | DEC-054 | Cross-cutting | Integration test | Planned |
| TR-TRX-003 | DEC-054, DEC-063 | Cross-cutting | Concurrency test | Planned |
| TR-TRX-004 | DEC-055 | BR-11 | Unit test, repository inspection | Planned |
| TR-TRX-005 | DEC-021, DEC-055 | FR-TRX-005, BR-11 | Integration test | Planned |
| TR-TRX-006 | DEC-034, DEC-061 | FR-TRX-006, BR-09, BR-12 | Concurrency test | Planned |
| TR-TRX-007 | DEC-018, DEC-061, DEC-062 | FR-TRX-006 | Concurrency test | Planned |
| TR-TRX-008 | DEC-039, DEC-061 | FR-TRX-005, FR-TRX-006 | Concurrency test | Planned |
| TR-CFG-001 | DEC-035 | Cross-cutting | Configuration inspection | Planned |
| TR-CFG-002 | DEC-035 | Cross-cutting | Configuration inspection | Planned |
| TR-CFG-003 | DEC-035 | Cross-cutting | Unit test | Planned |
| TR-CFG-004 | DEC-035 | Cross-cutting | Unit test | Planned |
| TR-CFG-005 | DEC-035 | Cross-cutting | Unit test, container smoke test | Planned |
| TR-CFG-006 | DEC-035 | Cross-cutting | Repository inspection | Planned |
| TR-CFG-007 | DEC-035 | Cross-cutting | Repository inspection | Planned |
| TR-LOG-001 | DEC-038 | Cross-cutting | Configuration inspection | Planned |
| TR-LOG-002 | DEC-036, DEC-038 | Cross-cutting | Integration test | Planned |
| TR-LOG-003 | DEC-038 | Cross-cutting | Integration test | Planned |
| TR-LOG-004 | DEC-038 | Cross-cutting | Integration test | Planned |
| TR-LOG-005 | DEC-038, DEC-062 | Cross-cutting | Integration test | Planned |
| TR-LOG-006 | DEC-038 | Cross-cutting | Integration test, repository inspection | Planned |
| TR-LOG-007 | DEC-038 | Cross-cutting | Unit test | Planned |
| TR-LOG-008 | DEC-038, DEC-042 | Cross-cutting | Container smoke test | Planned |
| TR-TST-001 | DEC-039 | Cross-cutting | Repository inspection | Planned |
| TR-TST-002 | DEC-039, DEC-051 | Cross-cutting | Unit test | Planned |
| TR-TST-003 | DEC-039, DEC-045 | Cross-cutting | Integration test | Planned |
| TR-TST-004 | DEC-045 | Cross-cutting | Configuration inspection | Planned |
| TR-TST-005 | DEC-012, DEC-045 | Cross-cutting | Repository inspection | Planned |
| TR-TST-006 | DEC-048 | The 51 acceptance scenarios (AC-CUS, AC-PRD, AC-ORD, AC-ITM) | CI verification | Planned |
| TR-TST-007 | DEC-021, DEC-055 | FR-TRX-005, BR-11 | Integration test | Planned |
| TR-TST-008 | DEC-061 | FR-TRX-006 | Concurrency test | Planned |
| TR-TST-009 | DEC-039, DEC-048 | Cross-cutting | CI verification | Planned |
| TR-TST-010 | DEC-048 | Cross-cutting | CI verification | Planned |
| TR-DCK-001 | DEC-042 | Cross-cutting | Repository inspection | Planned |
| TR-DCK-002 | DEC-042 | Cross-cutting | Repository inspection | Planned |
| TR-DCK-003 | DEC-027, DEC-042 | Cross-cutting | Repository inspection | Planned |
| TR-DCK-004 | DEC-027, DEC-042 | Cross-cutting | Container smoke test | Planned |
| TR-DCK-005 | DEC-042 | Cross-cutting | Container smoke test | Planned |
| TR-DCK-006 | DEC-030, DEC-042 | Cross-cutting | Container smoke test | Planned |
| TR-DCK-007 | DEC-042 | FR-SYS-001 | Container smoke test | Planned |
| TR-DCK-008 | DEC-042 | Cross-cutting | Configuration inspection, container smoke test | Planned |
| TR-DCK-009 | DEC-035, DEC-042 | Cross-cutting | Repository inspection | Planned |
| TR-DCK-010 | DEC-042 | Cross-cutting | Container smoke test | Planned |
| TR-DCK-011 | DEC-031, DEC-042 | Cross-cutting | Container smoke test, migration test | Planned |
| TR-DCK-012 | DEC-042, DEC-048 | Cross-cutting | Container smoke test, CI verification | Planned |
| TR-SEC-001 | None | Cross-cutting | Repository inspection | Partial evidence reported: `.gitignore` was created in Step 06.01 and no commit exists yet. Final verification Planned at first commit |
| TR-SEC-002 | DEC-035 | Cross-cutting | Repository inspection | Planned |
| TR-SEC-003 | DEC-012, DEC-045 | Cross-cutting | Repository inspection | Planned |
| TR-SEC-004 | DEC-018, DEC-024 | BR-14 | Integration test | Planned |
| TR-SEC-005 | DEC-029 | Cross-cutting | Repository inspection | Planned |
| TR-SEC-006 | DEC-018, DEC-062 | Cross-cutting | Integration test | Planned |
| TR-SEC-007 | None | Cross-cutting | Configuration inspection | Planned |
| TR-SEC-008 | None | Cross-cutting | Configuration inspection | Planned |
| TR-SEC-009 | DEC-043, DEC-048 | Cross-cutting | Security audit, CI verification | Planned |
| TR-SEC-010 | None | Cross-cutting | Repository inspection | Planned |

## 20. Release Quality Gates

These are release acceptance requirements. They are not current implementation results.

| Quality Gate | Required Result |
|---|---|
| Dependency lockfile | Consistent |
| Ruff linting | Zero violations |
| Ruff formatting | Successful |
| mypy | Zero reported type errors |
| Automated tests | All pass |
| Overall application line coverage | At least 85% |
| Domain line coverage | At least 90% |
| Application line coverage | At least 90% |
| Critical business rules | All verified |
| Functional acceptance scenarios | All 51 verified |
| Database migrations | Successful |
| Transaction rollback | Verified |
| Concurrent operations | Verified |
| Docker build | Successful |
| Container health check | Successful |
| Local and container functional parity | Verified |
| Dependency security audit | No unresolved high or critical vulnerabilities |
| Documentation consistency | Verified |
| Repository integrity | Verified |

## 21. Technical Risks and Limitations

### 21.1. Known Risks

These are risks and limitations. None is an observed implementation defect, because no implementation exists.

- Python 3.14 dependency compatibility is unverified.
- SQLite has limited write concurrency.
- The immediate-transaction configuration must be tested with SQLAlchemy.
- Domain-to-ORM mapping adds maintenance responsibilities.
- Configuration limits may conflict with persisted data if not managed correctly.
- The existing functional acceptance suite has coverage gaps.
- The application has no authentication or authorization.
- macOS compatibility is unverified.
- The dependency security audit tool is undecided.
- Several functional API contract questions are unresolved.
- Mermaid rendering and GitBook compatibility have not been fully verified.

### 21.2. Open Technical Questions

These questions have not been decided.

| # | Question |
|---|---|
| OT-1 | What happens to already persisted records when a configured limit is later reduced? |
| OT-2 | What are the environment variable names, the nested override syntax and the merge behaviour? |
| OT-3 | How does a container override `server.host`, given that the example default is `127.0.0.1`? |
| OT-4 | Which dependency security audit tool is used? |
| OT-5 | What is the exact SQLAlchemy mechanism for immediate write transactions? |
| OT-6 | Is `busy_timeout_ms: 5000` a chosen value? The example is not a decision. |
| OT-7 | Which header carries the request correlation ID, and how is it generated? |
| OT-8 | Which logging formats exist besides `text`? |
| OT-9 | How are migrations applied at container startup (TR-DCK-011)? |
| OT-10 | Which packages count as the "domain layer" and "application layer" for coverage measurement? This depends on the layout in `docs/architecture.md`. |

### 21.3. Unresolved Functional Contract Questions

Q1 to Q13 in `docs/functional-requirements.md`, section 17.4, remain open. Their topics are:

- Business-limit error handling (Q1)
- The 405 error code (Q2)
- Unknown routes and malformed identifiers (Q3)
- The `details` array structure (Q4)
- Omitted and nullable PUT fields (Q5, Q6)
- The confirm response body (Q7)
- Invalid pagination values (Q8)
- Order collection contents (Q9)
- `updated_at` semantics (Q10)
- Email case, email length and product-name trimming (Q11)
- Non-lock persistence failures (Q12)
- Error precedence (Q13)

The exact wording is in the functional requirements document. Nothing in this document answers them.

## 22. Deferred Technologies and Capabilities

Excluded from Phase 1:

- PostgreSQL implementation
- Redis
- Celery
- RabbitMQ
- Kubernetes
- Async SQLAlchemy
- Generic Repository abstraction
- External dependency injection frameworks
- Microservices
- Event Sourcing
- CQRS
- Distributed transactions
- External observability infrastructure
- Claude Code-specific training configuration

The baseline repository must not contain these Phase 2 training files (DEC-046):

- `CLAUDE.md`
- `.claude/`
- `.mcp.json`
- `labs/`

## 23. Technical Requirement Change Management

Technical requirements change only through this process:

1. Identify the affected technical requirement.
2. Explain the reason for the change.
3. Identify the affected functional requirements.
4. Identify the affected architectural decisions.
5. Evaluate security, performance, compatibility and maintenance consequences.
6. Obtain explicit approval.
7. Update the relevant project documents.
8. Update affected verification activities.
9. Validate consistency.

Rules:

- Existing requirement identifiers remain traceable.
- Requirements are never silently removed, renumbered or changed.
- A change that conflicts with an approved decision follows the decision change procedure in `docs/decisions.md`.
- Resolving an open question in section 21 is a change and follows this process.
