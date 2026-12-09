# Order Management API

A retail order management REST API built with FastAPI. It manages customers, products, orders and order items, and it enforces real business rules (draft and confirmed orders, price snapshots, deletion protection) instead of being a plain CRUD service.

The project is a teaching baseline. It demonstrates layered architecture, a behaviour-rich domain model, exact money arithmetic and reproducible tooling. It will be the starting point of a separate Claude Code training repository. Claude Code is not a runtime dependency.

## Status

| Item | State |
|---|---|
| Version | 1.0.0 |
| Business endpoints | 21 implemented, plus 4 system endpoints |
| Automated tests | 447 passing |
| Docker | Built and verified (container, migration, health check, data persistence) |
| Continuous Integration | GitHub Actions workflow included |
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
| Composition root | `app/bootstrap.py`, `app/main.py` | Builds and connects everything. `create_app()` is the application factory |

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

Defaults are in `config/settings.yaml`. Environment variables override them. They use the `OMA_` prefix and `__` between levels.

| Variable | Default | Meaning |
|---|---|---|
| `OMA_DATABASE__URL` | `sqlite:///./data/order_management.db` | SQLAlchemy database URL |
| `OMA_DATABASE__BUSY_TIMEOUT_MS` | `5000` | How long to wait for a locked database before returning 503 |
| `OMA_DATABASE__ECHO` | `false` | Log SQL statements. Parameter values stay hidden |

A local `.env` file and `config/settings.local.yaml` are also read, and both are ignored by Git.

## Docker

Start the application. The container applies the migrations, then starts Uvicorn:

```bash
docker compose up --build -d
```

Stop it:

```bash
docker compose down
```

- The API is published on `127.0.0.1:8000` only, so it is reachable from your machine but not from the network.
- The SQLite database lives in the named volume `order-management-api_sqlite-data`. It survives `docker compose down`, restarts and rebuilds. Only `docker compose down -v` deletes the data.
- The container runs as an unprivileged user, and the image contains runtime dependencies only.
- `docker compose ps` shows the health state, which comes from `GET /health`.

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

Tests use temporary SQLite databases and synthetic data. They never touch `data/`. They cover the domain rules, the services, the repositories and Unit of Work (including real lock behaviour and a two-connection concurrency scenario), the migration and all 21 endpoints.

Current results: **447 tests passing**, measured with branch coverage.

| Scope | Line coverage | Branch coverage |
|---|---:|---:|
| Whole application | 99.8% | 97.6% |
| Domain | 100% | 100% |
| Application | 100% | 100% |
| Infrastructure | 99.4% | 94.3% |
| Presentation | 100% | 100% |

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

## Documentation

The `docs/` folder holds the **historical planning documents** (context, decisions, requirements, architecture and roadmap). They were written before the implementation and have not been updated to match it. They still contain open questions and planned wording. For example, three error codes used by the API are not in their approved list. Where they differ from the code, the code, the OpenAPI specification and this README are authoritative.

## Future Development

Possible Phase 2 extensions are discount strategies, order cancellation, refund eligibility, inventory management and advanced filtering. A separate training repository, `claude-code-fastapi-labs`, is planned once this baseline is released. Neither exists yet.

## License

**This repository currently has no license.** MIT has been proposed, but the project owner has not yet confirmed the license type, the copyright year and the copyright holder, so no `LICENSE` file exists. Public visibility does not grant any right to use, copy or modify the code. Until a license is added, all rights are reserved.
