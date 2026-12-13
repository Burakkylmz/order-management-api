# Order Management API

A retail order management REST API built with FastAPI. It manages customers, products, orders and order items, and it enforces real business rules (draft and confirmed orders, price snapshots, deletion protection) instead of being a plain CRUD service.

The project is a teaching baseline. It demonstrates layered architecture, a behaviour-rich domain model, exact money arithmetic and reproducible tooling. It will be the starting point of a separate Claude Code training repository. Claude Code is not a runtime dependency.

## Status

| Item | State |
|---|---|
| Version | 1.0.0. Database seeding is not released yet, see the [CHANGELOG](CHANGELOG.md) |
| Business endpoints | 21 implemented, plus 4 system endpoints |
| Automated tests | 728 passing on Windows and Linux |
| Line coverage | 99.38% |
| Branch coverage | 97.31% |
| Docker, 1.0.0 baseline | Built and verified (container, migration, health check, data persistence) |
| Docker, database seeding | Verified manually in a local Docker runtime (Linux containers) |
| Continuous Integration | GitHub Actions workflow included. **NOT VERIFIED** for the database seeding changes, which it has not run |
| License | **None yet.** See [License](#license) |

## Features

- **Customers:** create, read, list, update and delete. Email addresses are validated and unique, ignoring case. A customer who has orders cannot be deleted.
- **Products:** create, read, list, update and delete. A product can be deactivated. An inactive product cannot be added to new orders, but existing order items keep working. A product used by an order item cannot be deleted.
- **Orders:** an order starts as a `DRAFT` and can be confirmed once it has at least one item. A `CONFIRMED` order cannot be changed or deleted. The total is always calculated by the system.
- **Order items:** add a product, change its quantity or remove it, only on draft orders. The product price is captured when the item is added, so later price changes do not affect existing items.
- **Limits:** price from 0.01 to 999999.99 TRY with at most two decimals, quantity from 1 to 10000, and at most 100 distinct items per order.
- **Money:** exact decimal arithmetic. The API accepts and returns money as decimal strings, for example `"1250.99"`.
- **Pagination:** `offset` and `limit` (default 50, maximum 100) on the customer, product and order collections, ordered by id.
- **Errors:** one JSON error format with stable error codes, correct HTTP status codes and no internal details in responses.
- **Transactions:** every operation is atomic. Concurrent writers are serialized by SQLite, and a lock that cannot be obtained returns HTTP 503.
- **Database seeding:** fills an empty database with a synthetic retail dataset, once and in one transaction. It is on by default with Docker Compose and off everywhere else. See [Database Seeding](#database-seeding).

## Technology Stack

| Area | Technologies |
|---|---|
| Language and dependencies | Python 3.14, uv |
| Web | FastAPI, Uvicorn, OpenAPI |
| Validation and configuration | Pydantic v2, Pydantic Settings, YAML, email-validator |
| Persistence | SQLAlchemy 2.0, SQLite, Alembic |
| Testing | Pytest, pytest-cov, HTTPX |
| Code quality | Ruff, mypy |
| Delivery | Docker, Docker Compose, GitHub Actions |

## Architecture

A modular monolith with a layered architecture. Source code dependencies point inward, and the domain depends on nothing else.

| Layer | Folder | Responsibility |
|---|---|---|
| Domain | `app/domain` | Entities, business rules and invariants. Standard library only |
| Application | `app/application` | Services (use cases), repository and Unit of Work contracts, DTOs |
| Infrastructure | `app/infrastructure` | SQLAlchemy repositories, data mappers, Unit of Work, settings |
| Presentation | `app/presentation` | FastAPI routers, request and response schemas, error handlers |
| Composition root | `app/bootstrap.py`, `app/main.py`, `app/seed.py` | Builds and connects everything. `create_app()` is the application factory, `app/seed.py` the seeding command |

Patterns used: Repository, Unit of Work, Data Mapper, Service Layer, Aggregate Root (`Order` owns its items), constructor-based dependency injection and an application factory.

```mermaid
flowchart TB
    PRES["Presentation"] -->|"imports"| APP["Application"]
    PRES -->|"imports"| DOM["Domain"]
    APP -->|"imports"| DOM
    INFRA["Infrastructure"] -->|"implements contracts of"| APP
    INFRA -->|"imports"| DOM
    CR["Composition root"] -.->|"connects"| PRES
    CR -.-> APP
    CR -.-> INFRA
```

```text
order-management-api/
├── app/                  application source (layers above)
├── config/settings.yaml  default configuration
├── config/seed/          seed dataset (JSON)
├── migrations/           Alembic migrations
├── tests/                domain, application, infrastructure and API tests
├── docs/                 historical planning documents
├── .github/workflows/    CI workflow
├── Dockerfile, compose.yaml, .dockerignore
├── pyproject.toml, uv.lock, alembic.ini, .python-version
└── README.md, CHANGELOG.md
```

## API Overview

All business endpoints are under `/api/v1`. The complete, current contract is the generated OpenAPI specification (see [Swagger UI](#swagger-ui)).

| Resource | Endpoints |
|---|---|
| Customers | `POST /customers`, `GET /customers`, `GET /customers/{customer_id}`, `PUT /customers/{customer_id}`, `DELETE /customers/{customer_id}` |
| Products | `POST /products`, `GET /products`, `GET /products/{product_id}`, `PUT /products/{product_id}`, `DELETE /products/{product_id}` |
| Orders | `POST /orders`, `GET /orders`, `GET /orders/{order_id}`, `PUT /orders/{order_id}`, `DELETE /orders/{order_id}`, `POST /orders/{order_id}/confirm` |
| Order items | `POST /orders/{order_id}/items`, `GET /orders/{order_id}/items`, `GET /orders/{order_id}/items/{item_id}`, `PUT /orders/{order_id}/items/{item_id}`, `DELETE /orders/{order_id}/items/{item_id}` |
| System | `GET /health`, `GET /docs`, `GET /redoc`, `GET /openapi.json` |

`PUT` replaces all writable fields. `DELETE` returns `204` with no body. The order collection returns orders without items, and a single order and the confirmation response include them. Errors look like this:

```json
{
  "error": {
    "code": "ORDER_ALREADY_CONFIRMED",
    "message": "A confirmed order cannot be modified.",
    "details": []
  }
}
```

## Local Installation

Prerequisites: Python 3.14, [uv](https://docs.astral.sh/uv/) and Git. Docker is only needed for the container workflow.

```bash
git clone https://github.com/Burakkylmz/order-management-api.git
cd order-management-api
uv sync --locked
```

### Database migration

The schema is created and updated by Alembic. It is not created at application startup, so run this before the first start and after every update:

```bash
uv run --locked alembic upgrade head
```

By default this creates the SQLite file `data/order_management.db`. The `data/` folder is created if needed and is ignored by Git.

### Application startup

```bash
uv run --locked uvicorn app.main:create_app --factory
```

The API is then available at `http://localhost:8000`. Stop it with `Ctrl+C`.

### Configuration

Settings come from the sources below. An earlier source wins over a later one:

1. Explicit arguments (`Settings(...)` in code, as the tests do)
2. Environment variables
3. A `.env` file in the working directory
4. `config/settings.local.yaml`
5. `config/settings.yaml`
6. Field defaults

Environment variables use the `OMA_` prefix and `__` between levels. `.env` and `config/settings.local.yaml` are ignored by Git.

| Variable | Local default | Compose default | Meaning |
|---|---|---|---|
| `OMA_DATABASE__URL` | `sqlite:///./data/order_management.db` | `sqlite:////data/order_management.db` | SQLAlchemy database URL |
| `OMA_DATABASE__BUSY_TIMEOUT_MS` | `5000` | `5000` | How long to wait for a locked database. A request then returns 503 |
| `OMA_DATABASE__ECHO` | `false` | `false` | Log SQL statements, see [SQL echo logging](#sql-echo-logging) |
| `OMA_SEED_ENABLED` | `false` | `true` | Allow [database seeding](#database-seeding) |

`compose.yaml` sets the three database variables to fixed values. It takes `OMA_SEED_ENABLED` from your shell or from a `.env` file in the project directory, and the shell wins.

How `OMA_SEED_ENABLED` behaves:

- **Locally** it is `false` unless you set it.
- **With Docker Compose** it is `true` unless you set it.
- **With `docker run`** it is `false`, because the image does not set it. Pass `-e OMA_SEED_ENABLED=true` to enable it.
- A `.env` file written for local use also affects Compose.
- An **empty value** becomes `true` in Compose. Given directly to the application or the seeding command, an empty value is invalid.
- An **invalid value** of any setting stops startup: the migration, the API and the seeding command all load the settings. A misspelled variable name is ignored without an error.

## Docker

Start the application. The container applies the migrations, runs database seeding and then starts Uvicorn:

```bash
docker compose up --build -d
```

Check the health state and follow the logs:

```bash
docker compose ps
docker compose logs -f
```

Keep `--build` after an update. Without it, Compose can reuse an older image.

Stop it:

```bash
docker compose down
```

- The API is published on `127.0.0.1:8000` only, so it is reachable from your machine but not from the network.
- The SQLite database lives in the named volume `order-management-api_sqlite-data`. It survives `docker compose down`, restarts and rebuilds. Only `docker compose down -v` deletes the data.
- The container runs as an unprivileged user, and the image contains runtime dependencies only.
- `docker compose ps` shows the health state, which comes from `GET /health`.

### Automatic seeding

The container runs its startup steps in order, and a failed step stops the chain:

```mermaid
flowchart TB
    start["Container start"] --> migrate["alembic upgrade head"]
    migrate -->|"success"| seed["python -m app.seed"]
    seed -->|"exit code 0"| server["uvicorn"]
    server --> health["Health check: GET /health"]
    migrate -->|"failure"| stop["Container exits, Uvicorn is not started"]
    seed -->|"failure"| stop
    stop --> restart["restart: unless-stopped starts it again"]
```

- Seeding is enabled by default with Compose. When it is disabled, the seeding step only logs that and exits with code 0.
- A failure that does not go away repeats with every restart. `docker compose logs` shows the error.

> **Verified in Docker.** This workflow was verified manually in a local Docker runtime with Linux containers, including failed startups and persistence across restarts and rebuilds. The automated tests do not build or run the image. They run the `CMD` of the `Dockerfile` on the host, with a stand-in for Uvicorn.

### Disabling automatic seeding

```powershell
# PowerShell
$env:OMA_SEED_ENABLED = "false"
docker compose up --build -d
Remove-Item Env:OMA_SEED_ENABLED   # so later commands are not affected
```

```bash
# bash
OMA_SEED_ENABLED=false docker compose up --build -d
```

The value applies to that command. A later `docker compose up` without it enables seeding again. To keep it off, put `OMA_SEED_ENABLED=false` in a `.env` file in the project directory.

Disabling seeding deletes no records and no execution marker. A disabled run also records nothing, so enabling seeding later follows the [rules of the execution marker](#idempotency-and-execution-marker).

### Existing databases

When a newer image starts on an existing volume:

- The database is upgraded to the latest migration revision, with or without seeding.
- Existing business records are never changed or deleted by seeding.
- If seeding is enabled and there is no marker yet:
  - A database **without customers, products and orders is seeded**, even if it was used before and emptied since.
  - A database with business records gets the marker `SKIPPED_EXISTING_DATA`, so it is not seeded later either.

If you want neither, start with seeding disabled.

### Database reset

> **Warning: this is destructive.** `docker compose down -v` deletes the volume of this Compose project, with every record and the execution marker. It cannot be undone without a backup. Do not run it on data you need.

```bash
docker compose down -v
docker compose up --build -d
```

With seeding enabled, the second command creates the dataset again. A restart, `docker compose down` followed by `up`, and a rebuild are **not** resets: the data stays.

### Alternative host port

If port 8000 is already in use, set `OMA_HOST_PORT`. The container still listens on 8000 internally.

```bash
# bash
OMA_HOST_PORT=8080 docker compose up --build -d
```

```powershell
# PowerShell
$env:OMA_HOST_PORT = "8080"; docker compose up --build -d
```

Swagger UI is then at `http://localhost:8080/docs`. Use the same value for `docker compose down`.

## Database Seeding

Database seeding turns an empty database into one that is ready for training, with a synthetic retail dataset. It:

- initializes a new database automatically with Docker Compose, and only on request elsewhere,
- records its decision in a persistent execution marker, so it acts once per database,
- writes all records and the marker in one transaction,
- never changes or deletes existing business data,
- can be run again without creating duplicates.

It is **not** a way to initialize production data and not a migration framework.

### Seed dataset

```text
config/seed/
├── customers.json
├── products.json
└── orders.json
```

Dataset version: `1`

| Entity | Records |
|---|---:|
| Customer | 20 |
| Product | 30 |
| Order | 50 |
| OrderItem | 150 |

Every record is synthetic, and every email address uses `example.com`. The dataset is meant for learning the API. It does not model sales or real customer behaviour, so do not use it for analysis.

It contains these cases:

- 26 active and 4 inactive products. Two inactive products appear in existing orders and two in none.
- 32 confirmed and 18 draft orders. Four of the drafts are empty.
- 16 customers with orders and 4 without.
- 5 products whose price changed after they were ordered. Their order items keep the earlier price (price snapshot).
- Products with order history, which the API does not allow to delete.
- Exact money: the totals of all orders add up to exactly 1073315.40 TRY.

Records refer to each other by keys such as `cust-001`, not by database ids, and the three files must have the same `dataset_version`. The loader checks structure, types, unique keys and references. Business rules are applied by the domain and the application services.

### Seeding architecture

| Component | Location | Responsibility |
|---|---|---|
| CLI entry point | `app/seed.py` | Loads settings, runs the seeder, logs the outcome and sets the exit code |
| Composition root | `database_seeder()` in `app/bootstrap.py` | Builds the seeder with its own engine and disposes the engine afterwards |
| `DatabaseSeeder` | `app/application/seeding/database_seeder.py` | Decides whether to seed, and creates the records in one transaction |
| `JoiningUnitOfWorkFactory` | `app/application/seeding/joining_unit_of_work.py` | Lets the existing services take part in the seeder's transaction |
| `SeedUnitOfWork`, `SeedExecutionRepository` | `app/application/seeding/contracts.py` | Contracts for the transaction and the marker |
| `SqlAlchemySeedUnitOfWork` | `app/infrastructure/persistence/sqlalchemy_seed_unit_of_work.py` | The normal Unit of Work plus the marker |
| `SqlAlchemySeedExecutionRepository` | `app/infrastructure/persistence/repositories/sqlalchemy_seed_execution_repository.py` | Reads and adds the marker |
| `SeedExecutionModel` | `app/infrastructure/persistence/models/seed_execution_model.py` | The `seed_executions` table |
| `JsonSeedDatasetLoader` | `app/infrastructure/seeding/json_dataset_loader.py` | Reads and checks the JSON files |

The application layer defines the contracts and infrastructure implements them, so dependencies still point inward.

```mermaid
flowchart TB
    cli["app/seed.py"] --> root["database_seeder() in app/bootstrap.py"]
    root --> seeder["DatabaseSeeder"]
    seeder --> source["SeedDatasetSource contract"]
    loader["JsonSeedDatasetLoader"] -.->|"implements"| source
    seeder --> services["CustomerService, ProductService, OrderService"]
    services --> domain["Domain model"]
    services --> joining["JoiningUnitOfWorkFactory"]
    joining --> contract["SeedUnitOfWork contract"]
    seeder --> contract
    sqluow["SqlAlchemySeedUnitOfWork"] -.->|"implements"| contract
    sqluow --> marker["SqlAlchemySeedExecutionRepository"]
    marker --> model["SeedExecutionModel"]
```

The seeder creates no rows itself for customers, products or orders. It calls the same application services as the API, so the same domain rules apply: it creates customers and products, creates orders and adds their items, confirms orders, then moves prices to their current value and deactivates products.

### Transaction management

1. The seeder opens one write transaction with `BEGIN IMMEDIATE`, so it holds SQLite's write lock before it reads anything.
2. Inside it, the seeder reads the marker and looks for existing data.
3. The application services work through a joining Unit of Work. Their `commit()` records that the operation finished, but **does not commit** anything.
4. A joined operation that fails or does not commit makes the whole transaction rollback-only, even if the error is caught.
5. The marker is added, and one physical commit makes the records and the marker durable together.

A failed run leaves neither business records nor a marker, so it can simply be run again. Automated tests cover failing statements and failing commits. The manual Docker verification also stopped and killed the container during the seeding transaction, with no partial data left. A second run that starts in the meantime waits for the lock and then acts on what it finds. If the busy timeout passes first, it fails.

The joining Unit of Work is **for seeding only**. It is safe because the services have no side effects outside the database. If a service ever gets an effect that follows its commit, such as sending a message, this design must be reviewed.

### Manual seeding

Run these from the project root, because `config/` is read relative to the working directory. The API itself never seeds at startup.

```powershell
# PowerShell
uv run --locked alembic upgrade head
$env:OMA_SEED_ENABLED = "true"
uv run --locked python -m app.seed
Remove-Item Env:OMA_SEED_ENABLED
```

```bash
# bash
uv run --locked alembic upgrade head
OMA_SEED_ENABLED=true uv run --locked python -m app.seed
```

The command logs to standard error. It exits with code `0` when seeding is disabled, completed, skipped because of existing data or already recorded, and with code `1` on any failure.

### Idempotency and execution marker

The table `seed_executions` holds at most one row: a status, the dataset version (only for `COMPLETED`) and the time in UTC. It is written in the same transaction as the data. The two stored states are final:

- `COMPLETED`
- `SKIPPED_EXISTING_DATA`

| Database state | Seeder behaviour |
|---|---|
| Empty database without marker | Seeds the dataset and records `COMPLETED` |
| Existing business data without marker | Records `SKIPPED_EXISTING_DATA` |
| `COMPLETED` marker exists | Skips |
| `SKIPPED_EXISTING_DATA` marker exists | Skips |
| Business records deleted, marker exists | Skips |
| Dataset version changed, marker exists | Skips. A new version does not reseed |
| Seeding disabled | The seeder does not access the database |
| Seeding fails | Rolls back and exits with a non-zero code |

## Migration Compatibility

Database seeding adds the Alembic revision `0002` (`migrations/versions/0002_add_seed_executions.py`), which follows `0001`.

- **Upgrade** creates the `seed_executions` table. Existing business tables and records are unchanged.
- **Downgrade** to `0001` drops that table. Business records are unchanged, but the marker history is lost.
- **Upgrading again** creates an empty table. Existing business records are still protected, because the next run records `SKIPPED_EXISTING_DATA`. An **empty database can be seeded again**.

A downgrade is not a way to reset data.

**Before going back to an older version:** version 1.0.0 cannot start on a database at revision `0002`. Alembic stops with `Can't locate revision identified by '0002'`. Back up the database, then downgrade it **with the newer code** before you switch:

```bash
uv run --locked alembic downgrade 0001
```

## Swagger UI

With the application running, open <http://localhost:8000/docs> to explore and try the API. ReDoc is at <http://localhost:8000/redoc> and the OpenAPI specification is at <http://localhost:8000/openapi.json>.

## Tests and Code Quality

```bash
uv run --locked pytest
uv run --locked pytest --cov=app --cov-report=term-missing -q
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy app
```

Tests use temporary SQLite databases and synthetic data. They never touch `data/`. They cover the domain rules, the services, the repositories and Unit of Work (including real lock behaviour and a two-connection concurrency scenario), the migrations and all 21 endpoints. For database seeding they cover:

- dataset validation, and a regression contract for dataset version 1
- business rules
- transaction atomicity, a failing physical commit and rollback
- idempotency and concurrency
- migration compatibility with existing data
- behaviour of the seeding command
- startup security

Some tests start real processes: the seeding command, Alembic and Uvicorn on a free local port. The tests of the container command need a POSIX shell (Git for Windows provides one) and are skipped without it. No test builds or runs the Docker image.

Current results: **728 tests passing** on Windows and on Linux (a local container). The coverage figures below were measured on Windows. GitHub Actions verification: **NOT VERIFIED**.

| Scope | Line coverage | Branch coverage |
|---|---:|---:|
| Whole application | 99.38% | 97.31% |
| Domain | 100% | 100% |
| Application | 100% | 100% |
| Infrastructure | 99.69% | 96.81% |
| Presentation | 100% | 100% |

Coverage does not measure the processes that tests start. Code that runs only there counts as uncovered, although it is tested. This mainly affects `app/seed.py` (89.66% line, 84.62% branch). The terminal report shows one combined percentage; `--cov-report=json` gives line and branch figures separately.

The GitHub Actions workflow (`.github/workflows/ci.yaml`) runs the lock check, a locked install, Ruff, mypy and the tests with coverage on every push and pull request.

## Security and Limitations

This is an education and demonstration baseline. **Do not deploy it as a public production API.**

- **No authentication or authorization.** Every endpoint is open to anyone who can reach it.
- **No TLS, rate limiting or CORS configuration.**
- **SQLite** allows one writer at a time and is meant for one application instance. Do not run several instances on the same database file. A lock that cannot be obtained within the timeout returns HTTP 503.
- **One currency**, TRY.
- **Docker** publishes the port on localhost only. Changing that exposes an unauthenticated API.
- **Public repository.** Use synthetic data only, and never commit credentials, `.env` files or database files. The application needs no secrets.
- Error responses do not contain SQL, stack traces or submitted values, and SQL parameter values are hidden from logs.

### Startup error handling and logging

Messages of configuration, database and parsing libraries can quote submitted values. The startup steps therefore do not print them:

| Step | A startup failure is reported as |
|---|---|
| Alembic | One `FAILED:` line with setting names and error types |
| Seeding command | Log records with UTC time: a category, error types and, for a dataset problem, the file or record. No traceback |
| Application factory, run by Uvicorn | A `RuntimeError` with setting names and error types. Uvicorn prints its traceback without the original error |

In the tested startup paths, raw configuration values, database credentials and sensitive dataset values are not logged. This describes those tested paths and is not a general security guarantee. **Logging while requests are served has not been audited** as part of this feature.

### SQL echo logging

`OMA_DATABASE__ECHO` is `false` by default. Enable it only for development and troubleshooting. SQL parameter values stay hidden, but the statements can be written to standard output, with local timestamps.

## Documentation

The `docs/` folder holds the **historical planning documents** (context, decisions, requirements, architecture and roadmap). They were written before the implementation and have not been updated to match it. They still contain open questions and planned wording. For example, three error codes used by the API are not in their approved list. Where they differ from the code, the code, the OpenAPI specification and this README are authoritative.

## Future Development

Possible Phase 2 extensions are discount strategies, order cancellation, refund eligibility, inventory management and advanced filtering. A separate training repository, `claude-code-fastapi-labs`, is planned once this baseline is released. Neither exists yet.

## License

**This repository currently has no license.** MIT has been proposed, but the project owner has not yet confirmed the license type, the copyright year and the copyright holder, so no `LICENSE` file exists. Public visibility does not grant any right to use, copy or modify the code. Until a license is added, all rights are reserved.
