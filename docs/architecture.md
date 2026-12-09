# Order Management API: Architecture

> **Document status:** Initial version, created during repository setup, before any application code exists.
> This document describes the **planned** architecture approved in Phase 1, Step 05. No component described here has been implemented, tested or verified.
> Method names are conceptual. They are not final signatures.

## 1. Purpose

This document consolidates the approved architecture of the Order Management API. It describes:

- Architectural boundaries and dependency direction.
- Component responsibilities.
- Domain behaviour, repository contracts, the Unit of Work and transaction management.
- Domain-to-ORM mapping and the database relationships.
- Dependency Injection, lifecycle, exception handling and testing architecture.
- Approved design patterns and future extension points.

It introduces no new architecture decisions. Rationale for each decision is in `docs/decisions.md` and is not repeated here.

## 2. Scope and Document Relationships

| Document | Role | Status |
|---|---|---|
| `docs/project-context.md` | Business context, scope and methodology | Exists |
| `docs/decisions.md` | The 66 approved engineering decisions (`DEC-nnn`) | Exists |
| `docs/functional-requirements.md` | Business rules, functional requirements, API contracts, acceptance scenarios | Exists |
| `docs/technical-requirements.md` | Technical requirements (`TR-...`) | Exists |
| `docs/architecture.md` | This document | This document |

Rules for using this document:

- Requirements are referenced, not repeated.
- Open functional questions (Q1 to Q13 in `docs/functional-requirements.md`, section 17.4) and open technical questions (OT-1 to OT-10 in `docs/technical-requirements.md`, section 21.2) are **not resolved** here. Open architectural questions are listed in section 27.3.
- Where this document describes an arrangement that no earlier document defined, it is labelled planned and conceptual.

## 3. Architectural Drivers

### 3.1. Functional Drivers

| Driver | Influence on the architecture |
|---|---|
| Customer, Product and Order Management | Three aggregates, each with its own repository contract and Application Service. |
| Nested OrderItem management | OrderItem has no repository or service. It is reached only through Order (DEC-006, DEC-015). |
| Order confirmation | A domain behaviour on Order, exposed through a dedicated use case (DEC-014). |
| Price snapshotting | OrderItem stores its own captured unit price (DEC-007, DEC-017). |
| Automatic monetary calculation | Calculation lives in the domain with exact decimals (DEC-033). |
| Transactional consistency | A Unit of Work with explicit commit and rollback (DEC-054, DEC-055). |

### 3.2. Quality Attributes

| Attribute | Architectural response |
|---|---|
| Maintainability | Focused layers, small components, no premature abstraction (DEC-010). |
| Testability | Domain and Application can be tested without FastAPI or a database (DEC-051, DEC-052, DEC-059). |
| Extensibility | Defined extension points for Phase 2 without implementing it (section 25). |
| Encapsulation | Aggregate-controlled state and externally immutable OrderItems (DEC-060). |
| Data integrity | Domain invariants plus database constraints (section 14). |
| Reproducibility | Locked dependencies and an application factory (DEC-027, DEC-063). |
| Operational simplicity | One deployable unit and file-based SQLite (DEC-049, DEC-030). |
| Framework independence | Framework-free Domain and Application DTOs (DEC-051, DEC-057). |
| Controlled concurrency | Immediate SQLite write transactions with short transactions (DEC-061). |

### 3.3. Constraints

| Constraint | Influence |
|---|---|
| Python 3.14, subject to compatibility verification | Not yet verified (DEC-026). |
| FastAPI, synchronous execution | Synchronous services, repositories and Sessions (DEC-028). |
| SQLAlchemy 2.0 and SQLite | Persistence is confined to Infrastructure (DEC-029, DEC-030). |
| Single currency TRY | No currency abstraction (DEC-019). |
| Public repository, synthetic data only | No real data in fixtures or seed data (DEC-012). |
| No authentication or authorization in Phase 1 | There is no security component in the architecture. The API is not production-ready. |

## 4. System Context

The application is a **single deployable REST API** (DEC-049).

| Actor or system | Role | Kind |
|---|---|---|
| REST API clients | Call the business endpoints | Runtime |
| Swagger UI and ReDoc | Interactive documentation served by the API | Runtime |
| SQLite persistence | File-based database | Runtime |
| Local and Docker runtime environments | Host the application process | Runtime |
| Developers and training participants | Build, run and study the application | Development |
| GitHub and CI infrastructure | Source hosting and independent quality checks | Delivery |

There are no external payment systems, message brokers or other services.

### DGM-01: System Context

```mermaid
flowchart LR
    subgraph RT["Runtime"]
        CL["REST API clients"]
        DOCS["Swagger UI and ReDoc<br/>served by the API"]
        API["Order Management API<br/>single deployable unit"]
        DB[("SQLite database file")]
        ENV["Local process or Docker container"]
    end
    subgraph DV["Development and delivery"]
        DEV["Developers and training participants"]
        GH["GitHub repository"]
        CI["GitHub Actions CI"]
    end
    CL -->|"HTTP and JSON"| API
    DOCS -->|"documentation requests"| API
    API -->|"reads and writes"| DB
    ENV -.->|"hosts"| API
    DEV -->|"write code and run"| API
    DEV -->|"push"| GH
    GH -->|"triggers"| CI
    CI -.->|"independent quality checks"| API
```

## 5. Architecture Overview

The architecture combines:

- A **Modular Monolith** (DEC-049).
- **Layered Architecture** with **inward dependencies** (DEC-005, DEC-050).
- A **behaviour-oriented Domain Model** (DEC-020).
- **Constructor-based Dependency Injection** (DEC-059).

| Layer | Responsibility |
|---|---|
| Domain | Business entities, invariants, policies and domain errors. No framework dependency (DEC-051). |
| Application | Use-case orchestration, repository and Unit of Work contracts, DTOs, application errors. |
| Infrastructure | Persistence, ORM models, mappers, configuration loading and logging setup. Implements Application contracts. |
| Presentation | HTTP interface: routers, request and response schemas, exception handlers, middleware. |
| Composition Root | Constructs and connects the concrete components. It is not a business layer. |

**Runtime execution flow** and **source code dependency direction** are different things. At runtime a request flows from Presentation down into Application, Domain and Infrastructure. In source code, Infrastructure imports inward and the Application Layer never imports Infrastructure. Diagram DGM-02 shows the runtime flow, and DGM-03 in section 6 shows the source dependencies.

### DGM-02: Layered Architecture (runtime flow)

```mermaid
flowchart TB
    C["Client"] --> P
    subgraph LAYERS["Layers"]
        P["Presentation<br/>routers, schemas, handlers, middleware"]
        A["Application<br/>services, DTOs, contracts"]
        D["Domain<br/>entities, policy, domain errors"]
        I["Infrastructure<br/>repositories, Unit of Work, ORM, mappers"]
    end
    P -->|"calls"| A
    A -->|"invokes behaviour"| D
    A -->|"calls through contracts"| I
    I -->|"reads and writes"| S[("SQLite")]
    R["Composition Root<br/>main.py and bootstrap.py"] -.->|"constructs and connects"| LAYERS
```

## 6. Architectural Dependency Rules

| Layer | Allowed internal dependencies |
|---|---|
| Domain | Domain |
| Application | Domain and Application |
| Infrastructure | Domain, Application and Infrastructure |
| Presentation | Domain, Application and Presentation |
| Composition Root | All necessary layers |

The **Domain Layer must not depend on**: FastAPI, Pydantic, SQLAlchemy, SQLite-specific infrastructure, or the Application, Presentation and Infrastructure layers.

Further rules (DEC-050, DEC-051, DEC-059):

- The Application Layer must not depend on concrete persistence implementations.
- Presentation must not directly instantiate concrete repositories or manage database transactions.
- Infrastructure implements contracts defined by the Application Layer.
- The Composition Root is the approved place for constructing and connecting concrete implementations.
- Circular imports are not allowed.

### DGM-03: Source Code Dependency Direction

```mermaid
flowchart TB
    PRES["Presentation"] -->|"imports"| APP["Application"]
    PRES -->|"imports"| DOM["Domain"]
    APP -->|"imports"| DOM
    INFRA["Infrastructure"] -->|"imports and implements contracts"| APP
    INFRA -->|"imports"| DOM
    CR["Composition Root"] -.->|"imports all"| PRES
    CR -.-> APP
    CR -.-> INFRA
    CR -.-> DOM
```

The Domain has no outgoing dependency. The arrows from Infrastructure and Presentation point inward.

## 7. Application Directory Structure

This is the **planned** target structure. No directory or file in it has been created. Components are created only when an approved implementation step requires them, and empty placeholder files are not generated (DEC-066). `__init__.py` files are omitted for readability.

```text
app/
├── __init__.py
├── main.py
├── bootstrap.py
│
├── domain/
│   ├── entities/
│   │   ├── customer.py
│   │   ├── product.py
│   │   ├── order.py
│   │   └── order_item.py
│   ├── enums/
│   │   └── order_status.py
│   ├── policies/
│   │   └── order_policy.py
│   └── exceptions.py
│
├── application/
│   ├── contracts/
│   │   ├── customer_repository.py
│   │   ├── product_repository.py
│   │   ├── order_repository.py
│   │   └── unit_of_work.py
│   ├── services/
│   │   ├── customer_service.py
│   │   ├── product_service.py
│   │   └── order_service.py
│   ├── dto/
│   │   ├── customer_dto.py
│   │   ├── product_dto.py
│   │   └── order_dto.py
│   └── exceptions.py
│
├── infrastructure/
│   ├── persistence/
│   │   ├── database.py
│   │   ├── models/
│   │   │   ├── base.py
│   │   │   ├── customer_model.py
│   │   │   ├── product_model.py
│   │   │   ├── order_model.py
│   │   │   └── order_item_model.py
│   │   ├── repositories/
│   │   │   ├── sqlalchemy_customer_repository.py
│   │   │   ├── sqlalchemy_product_repository.py
│   │   │   └── sqlalchemy_order_repository.py
│   │   ├── mappers/
│   │   │   ├── customer_mapper.py
│   │   │   ├── product_mapper.py
│   │   │   ├── order_mapper.py
│   │   │   └── money_mapper.py
│   │   └── sqlalchemy_unit_of_work.py
│   ├── configuration/
│   │   ├── settings.py
│   │   └── settings_loader.py
│   └── logging/
│       └── logging_config.py
│
└── presentation/
    └── api/
        ├── dependencies.py
        ├── exception_handlers.py
        ├── middleware.py
        ├── schemas/
        │   ├── customer_schema.py
        │   ├── product_schema.py
        │   ├── order_schema.py
        │   ├── order_item_schema.py
        │   └── error_schema.py
        └── routers/
            ├── customers.py
            ├── products.py
            ├── orders.py
            ├── order_items.py
            └── health.py
```

## 8. Domain Layer

### 8.1. Responsibilities

The Domain Layer contains Customer, Product, Order, OrderItem, OrderStatus, OrderPolicy and domain exceptions. It uses standard Python classes, enums, dataclasses and other standard library capabilities.

| Component | Conceptual state | Conceptual behaviour |
|---|---|---|
| Customer | id, first_name, last_name, email, created_at, updated_at | `update_profile()` |
| Product | id, name, description, price, is_active, created_at, updated_at | `update_details()`, `change_price()`, `set_active()` |
| Order (Aggregate Root) | id, customer_id, status, items, total_amount, created_at, updated_at | `add_item()`, `remove_item()`, `update_item_quantity()`, `change_customer()`, `calculate_total()`, `confirm()` |
| OrderItem | id, order_id, product_id, quantity, unit_price, subtotal | Preserves the captured price, keeps the quantity valid, calculates its subtotal |
| OrderStatus | DRAFT, CONFIRMED | None |
| OrderPolicy | Limits for price, quantity and order size | Immutable |

Customer and Product protect their own valid state. Email uniqueness needs Application Layer coordination and database integrity protection. Changing a Product's current price never affects existing order items (DEC-007).

### 8.2. Order Aggregate Root

Order protects (DEC-006, DEC-008, DEC-016, DEC-020, DEC-060):

- The order lifecycle invariants.
- Duplicate product prevention.
- Confirmed order immutability.
- The maximum number of distinct items.
- Order item ownership.
- Consistent total calculation.
- Prevention of confirming an empty order.

Status, the item collection and the calculated total are not freely writable by external callers. Order references its Customer by `customer_id` and each item references its Product by `product_id`. It does not hold other aggregates.

### 8.3. OrderItem

OrderItem is **externally immutable**. Callers cannot change an item's quantity directly. The parent Order may replace an item with an updated instance while preserving its identity and captured price (DEC-060, DEC-064).

### 8.4. OrderStatus

Phase 1 supports only DRAFT and CONFIRMED. CANCELLED is a future extension and is not part of the Phase 1 state model.

### 8.5. OrderPolicy

OrderPolicy is a planned immutable object that carries the approved monetary, quantity and order-size limits (DEC-047). Configuration may reduce the supported upper limits but cannot raise them above the hard safety limits. The Domain does not read configuration. Validated configuration builds the policy, which is supplied through the Composition Root (section 18).

How reduced limits affect existing persisted records is **not approved**. It remains open (OT-1 in the technical requirements, AQ-1 in section 27.3).

### DGM-04: Domain Model

Attribute and method names are conceptual.

```mermaid
classDiagram
    class Customer {
        +id
        +first_name
        +last_name
        +email
        +created_at
        +updated_at
        +update_profile()
    }
    class Product {
        +id
        +name
        +description
        +price
        +is_active
        +created_at
        +updated_at
        +update_details()
        +change_price()
        +set_active()
    }
    class Order {
        <<Aggregate Root>>
        +id
        +customer_id
        +status
        +total_amount
        +created_at
        +updated_at
        +add_item()
        +remove_item()
        +update_item_quantity()
        +change_customer()
        +calculate_total()
        +confirm()
    }
    class OrderItem {
        <<immutable>>
        +id
        +order_id
        +product_id
        +quantity
        +unit_price
        +subtotal
    }
    class OrderStatus {
        <<enumeration>>
        DRAFT
        CONFIRMED
    }
    class OrderPolicy {
        <<immutable>>
        +price_limits
        +quantity_limits
        +max_items_per_order
    }
    Order "1" *-- "0..*" OrderItem : composition
    Order --> OrderStatus : has
    Order ..> OrderPolicy : checks limits
    Order ..> Customer : references by customer_id
    OrderItem ..> Product : references by product_id
```

### DGM-05: Order Lifecycle

```mermaid
stateDiagram-v2
    [*] --> DRAFT : order created
    DRAFT --> DRAFT : change customer, add, update or remove item
    DRAFT --> CONFIRMED : confirm (at least one item required)
    DRAFT --> [*] : order deleted
    note right of CONFIRMED : modification and deletion are denied
```

Cancellation is a future extension and is not shown.

## 9. Application Layer

### 9.1. Application Services

The layer uses three services: **CustomerService**, **ProductService** and **OrderService**. There is no independent OrderItemService, because items are managed through Order (DEC-006).

| Service | Responsibilities |
|---|---|
| CustomerService | Create, retrieve, list, update and delete customers |
| ProductService | Create, retrieve, list, update and delete products |
| OrderService | Create, retrieve, list, update and delete orders. Confirm an order. Add, retrieve, list, update and remove order items |

Services coordinate repository access, cross-aggregate validation, domain method execution, transaction boundaries, DTO construction and application-level exceptions. Examples of cross-aggregate validation are checking that a customer or product exists, that a product is active when added, and that a customer or product referenced by existing orders is not deleted (BR-04, BR-10).

Services must not write SQL, instantiate concrete repositories, implement HTTP responses, or duplicate domain behaviour unnecessarily.

### 9.2. Object Representations

| Representation | Layer | Framework dependency |
|---|---|---|
| Pydantic API schema | Presentation | Pydantic |
| Application DTO | Application | None (standard dataclasses preferred) |
| Domain entity | Domain | None |
| SQLAlchemy ORM model | Infrastructure | SQLAlchemy |

- DTOs are introduced only where a structured input or output is justified. There is no DTO for every primitive argument (DEC-057).
- Application Services never return live ORM objects.
- Unresolved API response contracts are not finalized here (Q7, Q9).

## 10. Repository Pattern

Three domain-specific repository contracts are defined as Python Protocols (DEC-052, DEC-053):

| Repository | Conceptual operations | SQLAlchemy implementation |
|---|---|---|
| CustomerRepository | get_by_id, get_by_email, list, add, update, delete, has_orders | SqlAlchemyCustomerRepository |
| ProductRepository | get_by_id, list, add, update, delete, has_order_items | SqlAlchemyProductRepository |
| OrderRepository | get_by_id, list, add, update, delete | SqlAlchemyOrderRepository |

There is **no** generic BaseRepository, **no** independent OrderItemRepository, and no transaction handling inside repositories.

Repositories must follow their behavioural contracts, use the Session supplied by the Unit of Work, return domain entities or framework-independent data, preserve database identity, avoid business state decisions and HTTP exceptions, and never commit independently.

### DGM-06: Repository Contracts

```mermaid
classDiagram
    class CustomerRepository {
        <<Protocol>>
        +get_by_id()
        +get_by_email()
        +list()
        +add()
        +update()
        +delete()
        +has_orders()
    }
    class ProductRepository {
        <<Protocol>>
        +get_by_id()
        +list()
        +add()
        +update()
        +delete()
        +has_order_items()
    }
    class OrderRepository {
        <<Protocol>>
        +get_by_id()
        +list()
        +add()
        +update()
        +delete()
    }
    class SqlAlchemyCustomerRepository
    class SqlAlchemyProductRepository
    class SqlAlchemyOrderRepository
    class FakeCustomerRepository
    class FakeProductRepository
    class FakeOrderRepository
    class Session {
        <<SQLAlchemy>>
    }
    SqlAlchemyCustomerRepository ..|> CustomerRepository
    SqlAlchemyProductRepository ..|> ProductRepository
    SqlAlchemyOrderRepository ..|> OrderRepository
    FakeCustomerRepository ..|> CustomerRepository
    FakeProductRepository ..|> ProductRepository
    FakeOrderRepository ..|> OrderRepository
    SqlAlchemyCustomerRepository --> Session : uses shared session
    SqlAlchemyProductRepository --> Session : uses shared session
    SqlAlchemyOrderRepository --> Session : uses shared session
    note for FakeCustomerRepository "Planned test double"
    note for FakeProductRepository "Planned test double"
    note for FakeOrderRepository "Planned test double"
```

## 11. Unit of Work Pattern

The Unit of Work coordinates the three repositories, **one** SQLAlchemy Session and **one** transaction boundary (DEC-054, DEC-055).

| Conceptual member | Responsibility |
|---|---|
| `__enter__()` | Enter the operation scope, initialize repositories, begin the appropriate transaction |
| `__exit__()` | Roll back unfinished work and close resources. It never commits |
| `commit()` | Commit explicitly, called by the Application Service |
| `rollback()` | Roll back the transaction |
| `customers`, `products`, `orders` | The repositories sharing the Session |

- A **Unit of Work Factory** provides a new operation scope for each business operation.
- Application Services decide when an operation is ready to commit.
- There is **no automatic commit** when the context manager exits.
- No successful HTTP response is returned before the relevant commit succeeds.
- Final Protocol signatures are not defined here.

### DGM-07: Unit of Work

```mermaid
classDiagram
    class UnitOfWorkFactory {
        <<Protocol>>
        +create()
    }
    class UnitOfWork {
        <<Protocol>>
        +customers
        +products
        +orders
        +__enter__()
        +__exit__()
        +commit()
        +rollback()
    }
    class SqlAlchemyUnitOfWork
    class Session {
        <<SQLAlchemy>>
    }
    class SqlAlchemyCustomerRepository
    class SqlAlchemyProductRepository
    class SqlAlchemyOrderRepository
    UnitOfWorkFactory ..> UnitOfWork : creates
    SqlAlchemyUnitOfWork ..|> UnitOfWork
    SqlAlchemyUnitOfWork *-- Session : owns one
    SqlAlchemyUnitOfWork *-- SqlAlchemyCustomerRepository
    SqlAlchemyUnitOfWork *-- SqlAlchemyProductRepository
    SqlAlchemyUnitOfWork *-- SqlAlchemyOrderRepository
    SqlAlchemyCustomerRepository --> Session : shared
    SqlAlchemyProductRepository --> Session : shared
    SqlAlchemyOrderRepository --> Session : shared
```

## 12. Transaction and Concurrency Architecture

This section preserves DEC-034, DEC-054, DEC-055 and DEC-061. The exact SQLAlchemy and SQLite integration mechanism is **not implemented** and remains subject to implementation testing (OT-5). Concurrency protection has **not** been tested.

### 12.1. Read Operations

Reads use an explicit read transaction (`BEGIN`). A complete order and its items are read consistently.

### 12.2. Write Operations

Writes use `BEGIN IMMEDIATE` **before** reading any state that determines whether a modification is valid. The transaction covers:

- The required resource reads.
- Business validation.
- Domain state changes.
- Persistence operations.
- Flush operations where necessary.
- The explicit commit.

Transactions stay short, and lock waiting is controlled.

### 12.3. Concurrent Confirmation and Item Creation

| Execution order | Required behaviour |
|---|---|
| Confirmation commits first | The later item operation reads CONFIRMED and is rejected. |
| Item operation commits first | Confirmation reads the updated order state. |
| A lock is not acquired within the waiting policy | The recognized temporary failure produces the approved HTTP 503 contract. |

The architecture must prevent any successful modification of an already confirmed order.

### DGM-08: Order Confirmation Sequence

```mermaid
sequenceDiagram
    participant C as Client
    participant R as Router
    participant S as OrderService
    participant U as Unit of Work
    participant O as OrderRepository
    participant E as Order
    participant D as SQLite
    C->>R: Confirm order request
    R->>S: Confirm order use case
    S->>U: Open operation scope
    U->>D: Begin write transaction (proposed BEGIN IMMEDIATE)
    alt lock not acquired within the waiting policy
        U-->>S: Recognized temporary failure
        S-->>R: Database unavailable error
        R-->>C: 503
    else lock acquired
        S->>O: Get order by id
        O->>D: Read order and items
        O-->>S: Order entity
        S->>E: confirm()
        alt order not found or domain rule violated
            E-->>S: Error
            S->>U: Roll back through scope exit
            S-->>R: Application or domain error
            R-->>C: 404 or 409
        else valid
            S->>O: Update order
            O->>D: Write changes
            S->>U: Commit explicitly
            U->>D: Commit
            D-->>U: Committed
            S-->>R: Result
            R-->>C: 200
        end
    end
```

### DGM-09: Concurrent Order Operations

Request A confirms an order. Request B adds an item to the same order. Both arrive while the order is DRAFT.

```mermaid
sequenceDiagram
    participant CA as Client A (confirm)
    participant SA as Service A
    participant D as SQLite
    participant SB as Service B
    participant CB as Client B (add item)
    CA->>SA: Confirm order
    CB->>SB: Add item to the same order
    alt Request A acquires the write lock first
        SA->>D: Begin write transaction (proposed BEGIN IMMEDIATE)
        SB->>D: Begin write transaction, waits within the waiting policy
        SA->>D: Read order, confirm, persist, commit
        SA-->>CA: 200
        D-->>SB: Write lock acquired
        SB->>D: Read order, status is CONFIRMED
        SB-->>CB: Item operation rejected and rolled back (409)
    else Request B acquires the write lock first
        SB->>D: Begin write transaction (proposed BEGIN IMMEDIATE)
        SA->>D: Begin write transaction, waits within the waiting policy
        SB->>D: Read order, add item, persist, commit
        SB-->>CB: 201
        D-->>SA: Write lock acquired
        SA->>D: Read updated order, confirm, persist, commit
        SA-->>CA: 200
    else Lock not acquired within the waiting policy
        D-->>SB: Temporary lock failure
        SB-->>CB: 503 DATABASE_TEMPORARILY_UNAVAILABLE
    end
    Note over SA,SB: Mechanism subject to implementation and concurrency testing
```

## 13. Infrastructure Layer

Infrastructure contains the SQLAlchemy engine configuration, the Session factory, ORM models, concrete repositories, Data Mappers, the SQLAlchemy Unit of Work, configuration loading and logging configuration. It implements Application contracts and never depends on Presentation.

| Domain entity | ORM model | Table |
|---|---|---|
| Customer | CustomerModel | customers |
| Product | ProductModel | products |
| Order | OrderModel | orders |
| OrderItem | OrderItemModel | order_items |

| Component | Responsibility |
|---|---|
| Engine | Application-wide database connectivity and connection configuration |
| Session factory | Creates a Session for each Unit of Work |
| Session | Unit of Work's unit of persistence work and transaction scope |
| ORM model | Persistence representation of a table. Holds no business behaviour |
| Repository | Implements a contract using the shared Session |
| Mapper | Converts between domain entities and ORM models |

## 14. Database Architecture

The conceptual model below is approved. Types are conceptual. No SQL or migration is defined here.

| Table | Columns |
|---|---|
| customers | id, first_name, last_name, email, created_at, updated_at |
| products | id, name, description, price_minor, is_active, created_at, updated_at |
| orders | id, customer_id, status, total_amount_minor, created_at, updated_at |
| order_items | id, order_id, product_id, quantity, unit_price_minor, subtotal_minor |

| Rule | Description |
|---|---|
| Primary keys | Database-generated positive integer `id` on every table (DEC-044) |
| Foreign keys | `orders.customer_id`, `order_items.order_id`, `order_items.product_id` |
| Unique normalized email | Customer email is unique after normalization |
| Composite uniqueness | `order_id` and `product_id` are unique together in `order_items` |
| Order status | Restricted to valid statuses |
| Monetary and quantity constraints | Positive prices, quantities and captured prices, non-negative order total |
| Referential integrity | Every foreign key must reference an existing row |

| Relationship | Deletion policy |
|---|---|
| Customer to Order | Restrict |
| Product to OrderItem | Restrict |
| Order to OrderItem | Cascade |

- Cascade deletion remains protected by domain and application rules that allow deletion only for draft orders.
- Cross-row total consistency is protected by the aggregate and the transaction strategy.
- Foreign key enforcement must be enabled on every relevant SQLite connection, including migration connections.
- The normalization mechanism for email is not defined here (see Q11 and AQ-6).

### DGM-10: Database ER Diagram

```mermaid
erDiagram
    customers ||--o{ orders : "places (RESTRICT)"
    orders ||--o{ order_items : "contains (CASCADE)"
    products ||--o{ order_items : "referenced by (RESTRICT)"
    customers {
        integer id PK
        text first_name
        text last_name
        text email UK
        timestamp created_at
        timestamp updated_at
    }
    products {
        integer id PK
        text name
        text description
        integer price_minor
        boolean is_active
        timestamp created_at
        timestamp updated_at
    }
    orders {
        integer id PK
        integer customer_id FK
        text status
        integer total_amount_minor
        timestamp created_at
        timestamp updated_at
    }
    order_items {
        integer id PK
        integer order_id FK "unique together with product_id"
        integer product_id FK "unique together with order_id"
        integer quantity
        integer unit_price_minor
        integer subtotal_minor
    }
```

## 15. Data Mapper Pattern

Domain entities and ORM models are kept separate (DEC-056). Mapping covers:

- ORM-to-domain and domain-to-ORM conversion.
- Identity preservation.
- Monetary conversion and timestamp conversion, each centralized in one place.
- Aggregate restoration.

Planned mapping components are CustomerMapper, ProductMapper, OrderMapper and a MoneyMapper or equivalent focused conversion functions. A class is not forced where a small pure function is clearer. Method signatures are not finalized.

Mapping rules:

- Database-generated identities may be absent before persistence. A Session flush may be used to obtain generated identifiers.
- Existing OrderItem identifiers are preserved. Items are not deleted and recreated during ordinary aggregate updates (DEC-064).
- Rehydration restores persisted state without replaying historical business operations, and without bypassing domain invariants unvalidated.
- Domain objects remain independent of active database sessions.
- Persisted monetary values stay consistent with domain calculations.

### DGM-11: Domain-to-ORM Mapping

```mermaid
flowchart LR
    subgraph DOM["Domain"]
        DC["Customer"]
        DP["Product"]
        DO["Order with OrderItems"]
    end
    subgraph MAP["Mappers"]
        MC["CustomerMapper"]
        MP["ProductMapper"]
        MO["OrderMapper"]
        MM["MoneyMapper or equivalent"]
    end
    subgraph ORM["ORM models"]
        OC["CustomerModel"]
        OP["ProductModel"]
        OO["OrderModel and OrderItemModel"]
    end
    DC <-->|"map"| MC <--> OC
    DP <-->|"map"| MP <--> OP
    DO <-->|"map"| MO <--> OO
    MP -->|"convert price"| MM
    MO -->|"convert amounts"| MM
```

## 16. Monetary Architecture

| Layer | Representation |
|---|---|
| Presentation | Decimal string |
| Domain | Python Decimal |
| Infrastructure | Integer minor currency units |

Example: API `"1250.99"`, Domain `Decimal("1250.99")`, SQLite `125099`.

- Arithmetic is exact. Money never passes through binary floating point (DEC-011, DEC-033).
- Product price is captured on the order item. Subtotal is quantity multiplied by the captured price, and the order total is the sum of item subtotals (DEC-007, DEC-017).
- Responses use exactly two decimal places. Invalid precision is rejected and not rounded silently (DEC-022).
- Conversion to and from minor units is centralized in the mapping layer (DEC-032, DEC-056).

The numerical safety limits and the proof that they fit in SQLite's integer range are in `docs/technical-requirements.md`, section 8. They are not repeated here.

### DGM-12: Monetary Representation

```mermaid
flowchart LR
    A["Presentation<br/>decimal string 1250.99"] -->|"validate, reject invalid precision"| B["Domain<br/>Decimal 1250.99"]
    B -->|"serialize with two decimals"| A
    B -->|"MoneyMapper converts to minor units"| C["Infrastructure<br/>integer 125099"]
    C -->|"MoneyMapper converts from minor units"| B
```

## 17. Presentation Layer

| Component | Responsibility |
|---|---|
| FastAPI routers | Receive requests, call an Application Service, return an HTTP response |
| Pydantic request schemas | Validate the request contract, including rejection of unknown fields |
| Pydantic response schemas | Shape responses, including monetary decimal strings |
| Dependency providers | Supply the appropriate Application Services to routers |
| Exception handlers | Translate exceptions into the approved API error contract |
| Request middleware | Request correlation and related cross-cutting HTTP concerns |

Routers must not calculate order totals, execute SQL, manage Sessions, commit transactions, implement domain state changes, or instantiate concrete repositories.

The 21 business endpoints and 4 system endpoints are defined in `docs/functional-requirements.md`. They are not repeated here. Unresolved API contract questions are not decided here.

## 18. Dependency Injection and Composition Root

Constructor-based Dependency Injection is used (DEC-059).

| File | Responsibilities |
|---|---|
| `app/main.py` | FastAPI application factory, router registration, middleware registration, exception handler registration, lifecycle integration |
| `app/bootstrap.py` | Construct validated settings, database infrastructure, the Session factory, the Unit of Work Factory and the Application Services. Provide the concrete dependency wiring |

- The Composition Root connects implementations to abstractions.
- Application Services receive their dependencies and never construct infrastructure.
- Presentation dependency providers obtain Application Services without importing concrete persistence implementations.
- The application factory supports configuration injection and test isolation (DEC-063).

### DGM-13: Dependency Injection

```mermaid
flowchart TB
    subgraph CR["Composition Root"]
        M["main.py<br/>application factory"]
        B["bootstrap.py<br/>wiring"]
    end
    B -->|"constructs"| ST["Validated settings"]
    B -->|"constructs"| EN["SQLAlchemy Engine"]
    EN --> SF["Session factory"]
    SF --> UF["Unit of Work Factory"]
    UF --> SV["Application Services"]
    ST -->|"builds"| PO["OrderPolicy"]
    PO --> SV
    M -->|"uses"| B
    M -->|"registers routers, middleware, handlers"| PR["Presentation"]
    PR -->|"dependency providers receive services"| SV
```

## 19. Component Lifecycle Management

| Component | Lifecycle |
|---|---|
| Validated settings | Application |
| SQLAlchemy Engine | Application |
| Session Factory | Application |
| Unit of Work Factory | Application |
| Stateless Application Services | Application |
| Unit of Work instance | Business operation |
| SQLAlchemy Session | Unit of Work |
| Repository instances | Unit of Work |
| Domain objects | Business operation |

- No globally shared database Session and no mutable global business state (DEC-063, TR-TRX-003).
- The application factory supports test isolation through controlled configuration and dependency construction.
- Resource cleanup: the Unit of Work closes its Session and rolls back unfinished work when its scope ends. Releasing Application-lifetime resources such as the Engine is the responsibility of the application lifecycle integration in the Composition Root. The mechanism is not selected here.
- Implementation-specific lifecycle APIs are not selected here.

## 20. Exception Handling Architecture

| Category | Purpose | Conceptual examples |
|---|---|---|
| Domain errors | Violations of domain invariants | OrderStateError, InvalidQuantityError, InvalidPriceError, DuplicateOrderItemError, EmptyOrderError |
| Application errors | Failures of use case execution | ResourceNotFoundError, ConflictError, PersistenceError, DatabaseUnavailableError |

Responsibilities (DEC-062):

- Domain classes never raise FastAPI `HTTPException`.
- Infrastructure translates recognized persistence failures into framework-independent application exceptions.
- Presentation translates exceptions into the approved API error contract.

| HTTP status | Category |
|---|---|
| 404 | Resource not found |
| 409 | Business conflict |
| 422 | Request or domain validation failure |
| 500 | Unexpected failure |
| 503 | Recognized temporary database failure |

Framework-required headers are preserved. The architecture introduces no new error codes. The mapping of individual exceptions to codes follows `docs/functional-requirements.md`, section 13. Open questions about business-limit errors (Q1), non-lock persistence failures (Q12), validation details (Q4) and error precedence (Q13) remain unresolved.

### DGM-14: Exception Handling

```mermaid
flowchart LR
    subgraph DOM["Domain"]
        DE["Domain errors"]
    end
    subgraph INF["Infrastructure"]
        PF["Recognized persistence failures"]
    end
    subgraph APP["Application"]
        AE["Application errors"]
    end
    subgraph PRE["Presentation"]
        EH["Exception handlers"]
        EC["Approved API error contract"]
    end
    DE -->|"propagate through services"| EH
    PF -->|"translated to framework-independent errors"| AE
    AE --> EH
    EH -->|"produces"| EC
    EC --> R["404, 409, 422, 500 or 503 response"]
```

## 21. Configuration and Logging Architecture

| Concern | Owner |
|---|---|
| YAML loading, local overrides, environment overrides | Infrastructure configuration components |
| Pydantic Settings validation | Infrastructure configuration components |
| Centralized logging configuration | Infrastructure logging component |
| Request correlation | Presentation middleware |
| Standard output logging | Logging configuration |

Precedence, highest to lowest: environment variables, `.env`, `config/settings.local.yaml`, `config/settings.yaml` (DEC-035).

- The Domain never reads YAML files or environment variables.
- Business policies are built from validated configuration and injected through the Composition Root.
- Merge semantics and environment variable syntax are undecided (OT-2).
- Related requirements: TR-CFG-001 to TR-CFG-007 and TR-LOG-001 to TR-LOG-008.

## 22. Testing Architecture

| Test category | Boundary exercised | Key characteristics |
|---|---|---|
| Domain unit tests | Domain | No FastAPI, no Session, no database |
| Application unit tests | Application | Repository and Unit of Work test doubles, orchestration and dependency inversion |
| Repository integration tests | Infrastructure | Temporary SQLite, mapping correctness, contract and integrity checks |
| API integration tests | Presentation through the application factory | Controlled configuration, isolated database, HTTP contract |
| Transaction and concurrency tests | Unit of Work and SQLite | Separate connections, explicit transactions, rollback, concurrent state transitions |
| Migration tests | Alembic and schema | Migration and schema integrity |
| Smoke tests | Local and Docker runtime | Startup and health check |

Coverage targets and the 51 baseline acceptance scenarios are defined in `docs/technical-requirements.md` and `docs/functional-requirements.md`. The 51 scenarios are **not** the complete release test suite. No test exists yet.

### DGM-15: Testing Architecture

```mermaid
flowchart TB
    subgraph TESTS["Planned test categories"]
        T1["Domain unit tests"]
        T2["Application unit tests"]
        T3["Repository integration tests"]
        T4["API integration tests"]
        T5["Transaction and concurrency tests"]
        T6["Migration tests"]
        T7["Smoke tests"]
    end
    T1 --> DOM["Domain"]
    T2 --> APP["Application"]
    T2 -.->|"uses"| TD["Planned test doubles"]
    T3 --> INF["Infrastructure"]
    T3 --> TDB[("Temporary SQLite")]
    T4 --> PRE["Presentation via application factory"]
    T4 --> IDB[("Isolated test database")]
    T5 --> UOW["Unit of Work with separate connections"]
    T6 --> MIG["Alembic migrations and schema"]
    T7 --> RUN["Local and Docker runtime"]
```

## 23. SOLID Compliance

The explanations below describe how the architecture is designed to support each principle. They do not claim verification in source code.

| Principle | In this architecture |
|---|---|
| Single Responsibility | HTTP handling, use case orchestration, domain behaviour, persistence and mapping are separate components. |
| Open/Closed | Defined extension points (section 25) allow new capabilities to be added with controlled change. Future features may still require changes to existing code. |
| Liskov Substitution | SQLAlchemy repositories and test doubles respect the same behavioural contracts and are interchangeable. |
| Interface Segregation | Focused Customer, Product and Order contracts instead of a large generic repository interface. |
| Dependency Inversion | Application Services depend on framework-independent abstractions, and Infrastructure implements them. |

Composition (a Unit of Work that owns repositories), encapsulation (aggregate-controlled state) and inward dependency direction support these principles together.

## 24. Design Pattern Register

| Pattern or mechanism | Status | Classification | Problem addressed | Related decisions |
|---|---|---|---|---|
| Repository | Phase 1 | Enterprise Application Pattern | Keeps persistence details away from business logic | DEC-052, DEC-053 |
| Unit of Work | Phase 1 | Enterprise Application Pattern | One consistent transaction boundary across repositories | DEC-054, DEC-055 |
| Data Mapper | Phase 1 | Enterprise Application Pattern | Keeps domain and persistence models independent | DEC-056 |
| Service Layer | Phase 1 | Enterprise Application Pattern | Coordinates use cases outside HTTP and persistence | DEC-028, DEC-058, DEC-059 (Application Services appear in these records, no dedicated decision) |
| Aggregate Root | Phase 1 | DDD concept | Single control point for Order and its items | DEC-006, DEC-060 |
| Dependency Injection | Phase 1 | Architectural mechanism | Removes construction of dependencies from consumers | DEC-059, DEC-058 |
| Application Factory | Phase 1 | Architectural mechanism | Isolated, configurable application instances | DEC-063 |
| Strategy | Phase 2 | GoF design pattern | Discount calculation exercises | DEC-065 |
| Specification | Phase 2 candidate | DDD concept | Possible future filtering and rules | None |
| State | Phase 2 candidate | GoF design pattern | Possible future order lifecycle | None |
| Observer | Deferred | GoF design pattern | None in Phase 1 | None |
| Singleton | Rejected | GoF design pattern | Would introduce globally shared mutable state | None (DEC-063 avoids global sessions and mutable global business state, but does not name Singleton) |
| Generic Repository | Rejected | Enterprise Application Pattern | Excluded in favour of focused contracts | DEC-053 |

No additional patterns are introduced. Phase 2 and deferred patterns are not implemented in the baseline. Among the entries above, Strategy (DEC-065) and Generic Repository (DEC-053) have explicit decision records. Specification, State, Observer and Singleton, and the Service Layer name itself, have no dedicated record in `docs/decisions.md`. Their statuses come from the instructions of this documentation step and are listed here without adding a decision.

## 25. Phase 2 Extension Points

| Future capability | Relevant architectural area |
|---|---|
| Discount calculation strategies | Domain and Application |
| Order cancellation | Domain lifecycle and Application |
| Refund eligibility | Domain policies and Application |
| Inventory management | Domain and persistence extensions |
| Advanced filtering | Application and repositories |
| CLAUDE.md and project rules | Repository-level engineering instructions |
| Subagents | Architecture, security and testing analysis |
| Skills | Reusable engineering procedures |
| Hooks | Quality control and automation |
| MCP | External information integration |

None of these is implemented in the baseline. The stable baseline will later be copied into the separate `claude-code-fastapi-labs` repository, which must record the baseline version and source commit. That repository has not been created (DEC-001, DEC-046).

## 26. Architecture Decision Traceability

| Architecture component | Related decisions | Related FR or BR | Related TR | Planned verification |
|---|---|---|---|---|
| Domain Model | DEC-003, DEC-004, DEC-020, DEC-051 | FR-ORD-007, FR-MNY-001, BR-13 | TR-TST-002 | Domain unit tests |
| Order Aggregate Root | DEC-006, DEC-008, DEC-016, DEC-060, DEC-064 | FR-ITM-001, FR-ITM-004, FR-ITM-005, FR-ORD-006, BR-09, BR-12 | TR-TRX-006 | Domain unit tests, API integration tests |
| Layering, modular monolith and dependency rules | DEC-005, DEC-049, DEC-050, DEC-051 | Cross-cutting | TR-TST-002 | Import review, domain unit tests |
| Repository contracts | DEC-052, DEC-053 | FR-CUS-005, FR-PRD-005, BR-10 | TR-TRX-004 | Repository integration tests, application tests with test doubles |
| Application Services | DEC-028, DEC-057, DEC-059 | FR-CUS-001, FR-PRD-001, FR-ORD-001, FR-ITM-001 | None | Application unit tests |
| Unit of Work | DEC-054, DEC-055 | FR-TRX-001, FR-TRX-002, FR-TRX-003, FR-TRX-005, BR-11 | TR-TRX-001, TR-TRX-002, TR-TRX-004, TR-TRX-005 | Transaction tests |
| Transaction management | DEC-021, DEC-034, DEC-061 | FR-TRX-004, FR-TRX-006, BR-11 | TR-TRX-006, TR-TRX-007, TR-TRX-008 | Concurrency tests |
| Data Mapper | DEC-036, DEC-056, DEC-064 | FR-MNY-003 | TR-MNY-002, TR-MNY-006 | Repository integration tests |
| Monetary representation | DEC-011, DEC-022, DEC-032, DEC-033, DEC-047 | FR-MNY-001, FR-MNY-002, FR-MNY-003, FR-MNY-004, FR-MNY-005, FR-MNY-006 | TR-MNY-001, TR-MNY-002, TR-MNY-003, TR-MNY-004, TR-MNY-005, TR-MNY-007 | Unit and integration tests |
| Database integrity | DEC-030, DEC-031, DEC-044 | BR-01, BR-02, BR-05, BR-10 | TR-DB-004, TR-DB-005, TR-DB-006 | Migration and integration tests |
| Presentation | DEC-013, DEC-014, DEC-015, DEC-023, DEC-024, DEC-037 | FR-ORD-006, FR-SYS-001, BR-14 | TR-SEC-004 | API integration tests |
| Dependency Injection | DEC-059 | Cross-cutting | None | Application unit tests with test doubles |
| Composition Root and application factory | DEC-058, DEC-063 | Cross-cutting | TR-CFG-004, TR-TRX-003 | API integration tests, smoke tests |
| Exception handling | DEC-018, DEC-062 | Cross-cutting | TR-SEC-006, TR-TRX-007 | API integration tests |
| Configuration | DEC-035, DEC-047 | Cross-cutting | TR-CFG-001, TR-CFG-004, TR-CFG-005 | Configuration tests |
| Logging | DEC-036, DEC-038 | Cross-cutting | TR-LOG-001, TR-LOG-003, TR-LOG-005 | Integration tests |
| Testing | DEC-039, DEC-045, DEC-048 | The 51 acceptance scenarios | TR-TST-003, TR-TST-006, TR-TST-009 | CI verification |
| Phase boundaries | DEC-001, DEC-009, DEC-025, DEC-046, DEC-065, DEC-066 | None | None | Review at each step |

## 27. Architectural Risks and Trade-offs

### 27.1. Known Risks

These are architectural expectations and risks. None is a verified implementation result.

| Risk | Mitigation established by the approved decisions |
|---|---|
| Additional mapping code | Mapping is centralized (DEC-056). Small pure functions are allowed |
| More architectural components | Components are added only when needed (DEC-010, DEC-066) |
| Domain and ORM mapping errors | Mapping is centralized (DEC-056). Repository integration tests for mapping correctness are planned (section 22) |
| SQLite write contention | Short transactions and controlled waiting (DEC-061) |
| Transaction-event integration uncertainty | Subject to implementation and concurrency testing (DEC-061) |
| Repository contract violations | Test doubles and implementations must satisfy the same contracts (DEC-052) |
| Incorrect aggregate restoration | Rehydration rules in section 15 |
| Configuration limit conflicts | Reduction-only policy (DEC-047). The effect on persisted data is unresolved |
| Excessive abstraction | DEC-010 |
| Circular dependencies | Inward dependency rules (DEC-050) |
| Context consumption by large documentation files | The documents are split by responsibility and reference each other |

### 27.2. Trade-offs

- More classes and mapping code are accepted in exchange for a framework-independent Domain.
- Serialized writers are accepted in exchange for simple, correct state checks under SQLite.
- A stored order total duplicates information derived from the items. It is protected by the aggregate and the transaction strategy.

### 27.3. Open Architectural Questions

These have not been decided.

| # | Question |
|---|---|
| AQ-1 | How does an Order obtain its OrderPolicy (at construction or per call), and how do reduced limits affect persisted records? |
| AQ-2 | Where is draft-only deletion eligibility enforced? The conceptual Order behaviours include no deletion check. |
| AQ-3 | What is the exact SQLAlchemy mechanism for `BEGIN` and `BEGIN IMMEDIATE`, and how does a Unit of Work choose between them? |
| AQ-4 | How is an Order restored from persisted state without bypassing invariants? |
| AQ-5 | How does the intended command `uvicorn app.main:app` obtain its application object, given that `main.py` hosts an application factory and global mutable state is avoided? |
| AQ-6 | How is customer email normalized for uniqueness, and is the original case preserved? This depends on Q11. |
| AQ-7 | Who sets `created_at` and `updated_at`, and when? This depends on Q10. |
| AQ-8 | Which exception represents exceeding the 100-item limit, and which status applies? This depends on Q1. |
| AQ-9 | Which packages count as the domain and application layers for coverage measurement? This is OT-10. |

The functional questions Q1 to Q13 and technical questions OT-1 to OT-10 remain open as stated in their documents.

## 28. Architecture Change Management

Architecture changes follow this process:

1. Identify the affected architecture component.
2. Identify the related decisions and requirements.
3. Explain the reason for the change.
4. Evaluate the architectural and operational consequences.
5. Obtain explicit approval.
6. Update the relevant decision and requirement documents.
7. Update the architecture documentation.
8. Update the implementation tasks and verification activities.
9. Validate consistency.

Approved architecture decisions are never silently changed. A change that conflicts with a decision follows the decision change procedure in `docs/decisions.md`.
