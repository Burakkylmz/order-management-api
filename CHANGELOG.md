# Changelog

All notable changes to this project are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project follows [Semantic Versioning](https://semver.org/).

## [1.0.0]

First stable baseline. The release date is added when the version is published.

### Added

- **Business API.** 21 endpoints under `/api/v1` for customers, products, orders and nested order items, including order confirmation. Collections are paginated with `offset` and `limit`.
- **System endpoints.** `GET /health` (liveness only), Swagger UI at `/docs`, ReDoc at `/redoc` and the OpenAPI specification at `/openapi.json`.
- **Business rules.**
  - Customer email addresses are validated, normalized and unique ignoring case.
  - Customers with orders and products used by order items cannot be deleted.
  - Inactive products cannot be added to orders, and existing items are kept.
  - Order item prices are captured when the item is added.
  - Draft orders can be changed. An order needs at least one item to be confirmed, and a confirmed order is immutable.
  - Limits: price up to 999999.99 TRY with two decimals, quantity 1 to 10000, at most 100 distinct items per order.
  - A product can appear only once per order, and items are always addressed through their own order.
- **Exact money.** Decimal arithmetic in the domain, integer minor units in the database, decimal strings in the API.
- **Persistence.** SQLite with SQLAlchemy 2.0 and an Alembic migration. Repository, Unit of Work and Data Mapper patterns. Write transactions take the database write lock up front, and `updated_at` changes only when data really changes.
- **Error contract.** One JSON error format with stable codes: 404, 405, 409, 422, 500 and 503, including `ORDER_ITEM_LIMIT_EXCEEDED`, `ROUTE_NOT_FOUND` and `METHOD_NOT_ALLOWED`. Responses never include SQL, stack traces or submitted values, and the `Allow` header is preserved on 405.
- **Configuration.** YAML defaults with `OMA_` environment overrides, and an application factory (`app.main:create_app`) that supports isolated test configuration.
- **Docker.** A multi-stage `Dockerfile` using uv and the lock file, running as a non-root user, and a `compose.yaml` with a localhost-only port, a named SQLite volume, migrations before startup and a health check.
- **Continuous integration.** A GitHub Actions workflow that runs the lock check, a locked install, Ruff, mypy and the tests with coverage.
- **Tests.** 447 automated tests with 99.8% line and 97.6% branch coverage. They include real SQLite lock behaviour and a two-connection confirmation and item-change scenario.
- **Documentation.** The README, and the historical planning documents in `docs/`.

### Known limitations

- The repository has no `LICENSE` file yet. MIT is proposed and awaits the owner's confirmation.
- There is no authentication or authorization, and the application is not intended for public production use.
- The planning documents in `docs/` are historical and were not reconciled with the final implementation.
