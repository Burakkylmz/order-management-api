# Order Management API: Project Context

> **Document status:** Initial version, created during repository setup, before any application code exists.
> This document describes the approved project context and intent. It does not describe implemented functionality.

## 1. Project Identity

| Attribute | Value |
|---|---|
| Project name | Order Management API |
| Repository name | `order-management-api` |
| Application type | RESTful Web API |
| Business domain | Retail and Order Management |
| Target release | `v1.0.0` |
| Programming paradigm | Object-Oriented Programming |
| Architecture | Layered Architecture with inward dependency rules |
| Application structure | Modular Monolith |
| Development methodology | Controlled incremental development |
| Repository visibility | Public |

## 2. Project Background

The project serves two purposes.

1. **Independent value.** It provides a usable Order Management API that demonstrates professional software engineering practices.
2. **Training baseline.** Its stable release will become the baseline application for a separate two-day Claude Code training program for software developers.

The application must be more substantial than a basic CRUD demonstration. It must also not grow into an unnecessarily complex enterprise platform.

## 3. Project Objectives

The application must:

- Provide functional customer, product and order management capabilities.
- Follow OOP and SOLID principles.
- Separate business logic from technical infrastructure.
- Protect domain invariants.
- Maintain transactional consistency.
- Support automated testing.
- Provide maintainable and extensible software components.
- Support local and containerized execution.
- Provide a reliable baseline for AI-assisted software engineering exercises.

## 4. Business Scenario

A retail company requires a REST API to manage:

- Customers
- Products
- Customer orders
- Order items
- Product price snapshots
- Order totals
- Order confirmation

The application must implement meaningful business behaviour rather than only database CRUD operations.

## 5. Target Users and Stakeholders

- Software Developers
- Software Engineers
- Technical Team Leads
- Software Architects
- Software Instructors
- Claude Code training participants
- Developers integrating with the REST API

No specific corporate customers or organizational requirements are assumed.

## 6. Business Domain

The domain is built around four entities. Their relationships are shown below. Attributes and persistence details are intentionally omitted.

```mermaid
erDiagram
    CUSTOMER ||--o{ ORDER : places
    ORDER ||--o{ ORDER_ITEM : contains
    PRODUCT ||--o{ ORDER_ITEM : "is referenced by"
```

| Relationship | Cardinality |
|---|---|
| Customer to Order | One Customer can have zero or more Orders. Each Order belongs to exactly one Customer. |
| Order to OrderItem | One Order can contain zero or more OrderItems. Each OrderItem belongs to exactly one Order. |
| Product to OrderItem | One Product can be referenced by zero or more OrderItems. Each OrderItem references exactly one Product. |

An empty draft order is valid, but an empty order cannot be confirmed.

## 7. Core Domain Entities

| Entity | Description |
|---|---|
| **Customer** | A customer who can create orders. |
| **Product** | A product available for purchase. |
| **Order** | A customer's purchase order. It controls its own lifecycle and is the **Aggregate Root** for OrderItem. |
| **OrderItem** | An individual product within an order, including its quantity and captured unit price. |

OrderItem modifications must be controlled through the parent Order.

## 8. Core Business Capabilities

Phase 1 must support:

- Customer CRUD operations
- Product CRUD operations
- Order CRUD operations
- Nested OrderItem management
- Order confirmation
- Automatic item subtotal calculation
- Automatic order total calculation
- Product price snapshotting
- Business rule validation
- Transaction management
- Basic collection pagination
- Health-check endpoint
- OpenAPI documentation

## 9. High-Level Business Rules

| ID | Rule |
|---|---|
| BR-01 | Customer email addresses must be unique and compared case-insensitively. |
| BR-02 | Product prices must be greater than zero. |
| BR-03 | Orders must reference existing customers. |
| BR-04 | New order items must reference existing, active products. |
| BR-05 | Order item quantities must be positive integers. |
| BR-06 | Product prices must be captured when items are added. |
| BR-07 | Order item subtotals must be calculated automatically. |
| BR-08 | Order totals must be calculated automatically. |
| BR-09 | Confirmed orders cannot be directly modified or deleted. |
| BR-10 | Customers and products referenced by orders cannot be deleted. |
| BR-11 | Related persistence operations must maintain transactional consistency. |
| BR-12 | An order must contain at least one item before confirmation. |
| BR-13 | New orders must start in the DRAFT state. |
| BR-14 | Clients cannot directly control calculated monetary values or order status. |
| BR-15 | Product price updates must not change existing order item prices. |

### Clarifications

These clarifications explain how the approved rules apply. They are not additional rules.

- Duplicate products within the same order are not allowed.
- Existing order items retain their original price snapshot when their quantities change.
- Product availability is checked when an item is added. Later product deactivation does not invalidate existing order items in Phase 1.

## 10. Order Lifecycle

Phase 1 supports two order states: `DRAFT` and `CONFIRMED`.

```mermaid
stateDiagram-v2
    [*] --> DRAFT : order created
    DRAFT --> CONFIRMED : confirm (at least one item required)
```

| State | Phase | Notes |
|---|---|---|
| `DRAFT` | Phase 1 | Initial state of every new order. |
| `CONFIRMED` | Phase 1 | Confirmed orders cannot be directly modified or deleted. |
| `CANCELLED` | Phase 2 (future extension) | Not part of Phase 1. Cancellation is not a Phase 1 capability. |

## 11. Engineering Principles

### 11.1. Principles

| Principle | Meaning in this project |
|---|---|
| Object-Oriented Programming | Business behaviour lives in domain objects, not in scattered procedural code. |
| SOLID | Classes have focused responsibilities and depend on abstractions. This keeps Phase 2 extensions such as discount strategies possible without rewriting existing code. |
| Separation of Concerns | Business rules, persistence and HTTP handling stay in separate layers. |
| Encapsulation | Order controls its OrderItems and its calculated totals. Callers cannot bypass its rules. |
| Dependency Inversion | Inner layers define the contracts. Outer layers implement them. |
| Dependency Injection | Collaborators are supplied through constructors, not created internally. |
| Composition over Inheritance | Behaviour is assembled from collaborating objects rather than deep class hierarchies. |
| Clean Code | Names and structure should make intent clear without explanatory comments. |
| DRY | Each business rule is defined in one place. |
| KISS | The simplest design that satisfies the approved scope is preferred. |
| YAGNI | Phase 2 features and out-of-scope capabilities are not anticipated in Phase 1 code. |
| Type Safety | Type annotations are used throughout and checked by static analysis. |
| Testability | Business logic can be tested without a web server or a database. |
| Maintainability | Code must be easy for a new developer, or an AI coding agent, to read and change safely. |
| Extensibility | Extension points exist where Phase 2 is expected to need them, without implementing Phase 2. |

### 11.2. Architecture Overview

The approved architecture consists of five parts.

| Part | Role |
|---|---|
| Domain Layer | Business entities and rules. It must remain independent of FastAPI, SQLAlchemy and SQLite. |
| Application Layer | Use-case orchestration. |
| Infrastructure Layer | Technical implementations such as persistence. |
| Presentation Layer | The HTTP interface. |
| Composition Root | The place where the application's objects are assembled. |

Dependencies point inward toward the Domain Layer.

The approved patterns and mechanisms are:

- Repository Pattern
- Unit of Work Pattern
- Data Mapper Pattern
- Service Layer
- Aggregate Root
- Constructor-based Dependency Injection
- Application Factory
- Protocol-based repository contracts

Detailed component design, dependency diagrams and class responsibilities will belong in `docs/architecture.md`. That document has **not yet been created**.

## 12. Technology Overview

| Area | Approved technology |
|---|---|
| Language and tooling | Python 3.14 (subject to dependency compatibility validation), uv |
| Web | FastAPI, Uvicorn |
| Validation and settings | Pydantic v2, Pydantic Settings |
| Persistence | SQLAlchemy 2.0, SQLite, Alembic |
| Configuration | YAML |
| Testing | Pytest, HTTPX, pytest-cov |
| Code quality | Ruff, mypy |
| Logging | Python standard logging |
| Containers | Docker, Docker Compose |
| Source control and CI | Git, GitHub, GitHub Actions |

Technical decisions:

- The application uses synchronous execution.
- Monetary calculations use Python `Decimal`. SQLite stores monetary values as integer minor currency units.
- TRY is the single supported currency.

Exact dependency versions, configurations and technical acceptance criteria will be documented separately.

## 13. Phase 1 Scope

Phase 1 develops, tests and validates the baseline Order Management API. It includes:

- Domain implementation
- Application Services
- Repository contracts and implementations
- Database persistence
- Database migrations
- Transaction management
- FastAPI endpoints
- Input validation
- Centralized exception handling
- Logging
- Configuration management
- Synthetic seed data
- Unit and integration testing
- Concurrency and rollback testing
- Docker integration
- Continuous Integration
- Technical documentation
- Stable release preparation

## 14. Phase 2 Scope

Phase 2 is a separate Claude Code training development project. None of its features belong in the Phase 1 baseline application.

| Category | Items |
|---|---|
| Planned application extensions | Discount calculation strategies, Strategy Pattern implementation, order cancellation, refund eligibility, inventory management, advanced filtering |
| Training capabilities | Claude Code Architecture, Agentic Harness, Context Engineering, Session Management, Permissions, CLAUDE.md, Project Rules, Agentic Software Engineering Workflow, Subagents, Skills, Hooks, MCP, Integrated Engineering Project |

## 15. Repository Separation Strategy

The project consists of two independent repositories.

```mermaid
flowchart LR
    A["order-management-api<br/>baseline application (Phase 1)"] -->|"release v1.0.0 transferred as an independent copy"| B["claude-code-fastapi-labs<br/>training materials and labs (Phase 2)"]
```

| Repository | Purpose |
|---|---|
| `order-management-api` | Contains the baseline application developed during Phase 1. |
| `claude-code-fastapi-labs` | Will contain the training materials, practical labs, instructor guides, Claude Code configurations and an independent copy of the baseline application. |

- The training repository has **not been created** and is not created as part of this project phase.
- After Phase 1 is completed and validated, release `v1.0.0` will provide the baseline for Phase 2.
- The training repository must record the baseline version and source commit when the application is transferred.
- Git submodules and nested Git repositories are not used.

## 16. Out-of-Scope Features

The following features are excluded from Phase 1:

- Authentication and authorization
- Frontend development
- Real payment gateway integration
- Multi-currency support
- Multi-tenancy
- Microservices
- CQRS
- Event Sourcing
- Distributed transactions
- Message brokers
- Kubernetes
- Redis
- Background task infrastructure
- Asynchronous database architecture

## 17. Development Methodology

Development follows controlled incremental implementation. Every development step follows this sequence:

1. Define the scope.
2. Review existing project documentation.
3. Verify the repository state.
4. Prepare an implementation plan when necessary.
5. Implement only the approved changes.
6. Validate the implementation.
7. Report modified files and verification results.
8. Stop and wait for approval.

Bulk implementation is prohibited. Claude Code must not automatically continue into the next development step.

## 18. Security and Data Policy

The repository is public. The application must:

- Use synthetic customer and product data.
- Never include real customer data.
- Never commit credentials or API keys.
- Never commit local configuration containing sensitive information.
- Never commit generated SQLite runtime databases.
- Validate external inputs.
- Protect internal exception details.
- Disable debug mode by default.
- Use localhost exposure by default.

The application is intended for education, local development and controlled demonstrations. Authentication and authorization are outside Phase 1, so it must **not** be described as a production-ready public API.

## 19. Project Success Criteria

Phase 1 will be considered successful when:

- All approved functional requirements are implemented.
- All defined functional acceptance scenarios pass.
- Domain invariants are protected.
- Transaction and concurrency requirements are verified.
- Static code quality checks pass.
- Approved coverage targets are satisfied.
- Database migrations are verified.
- Local and Docker execution are validated.
- Project documentation is complete and consistent.
- No known blocking defects remain.
- The stable baseline release is ready for Phase 2.

These are targets. None of them has been achieved yet.

## 20. Documentation Strategy

This document provides high-level project context. It deliberately omits source code, detailed API contracts, database schemas and class definitions. Those belong in more specific documents.

| Document | Purpose | Status |
|---|---|---|
| `docs/project-context.md` | Business context, objectives, principles, scope and methodology. | This document |
| `docs/architecture.md` | Component design, dependency diagrams and class responsibilities. | Planned, **not yet created** |
| Technical specification documents | Exact dependency versions, configurations and technical acceptance criteria. | Planned, names and locations to be defined, **not yet created** |

Once the application is implemented, the REST API contract is expected to be exposed through the generated OpenAPI documentation (see section 8).
