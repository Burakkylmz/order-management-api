# Order Management API: Architecture Decision Register

> **Document status:** Initial version, created during repository setup, before any application code exists.
> Every decision below has **design approval** (status `Accepted`). None of them has been implemented or verified yet. See section 11.

## 1. Purpose

This document is the Architecture Decision Register for the Order Management API. It consolidates the 66 engineering decisions approved during Phase 1, Steps 02 to 05, in one structured place.

It is intended to:

- Preserve each decision's identifier, title and approved meaning.
- Record the rationale and trade-offs behind each decision.
- Show how decisions relate to each other.
- Define how decisions are validated and how they may be changed later.

This register records approved decisions only. It introduces no new decisions, and it does not describe implemented functionality.

## 2. Relationship to Other Project Documents

| Document | Role | Status |
|---|---|---|
| `docs/project-context.md` | Business context, objectives, scope and methodology. Decisions here are consistent with it. | Exists |
| `docs/decisions.md` | This register of approved engineering decisions. | This document |
| `docs/functional-requirements.md` | Business rules, functional requirements, API contracts and the 51 baseline acceptance scenarios. | Exists. Under review: conditional approval only, with open contract questions (status per [tasks.md](tasks.md), section 8). See [functional-requirements.md](functional-requirements.md) |
| `docs/architecture.md` | Detailed component design, dependency diagrams and class responsibilities. | Exists. Under review: the implementation report has not yet been reviewed by the owner (status per [tasks.md](tasks.md), section 8). See [architecture.md](architecture.md) |
| Technical specification documents | Exact dependency versions, configurations and technical acceptance criteria. | Partly exists as [technical-requirements.md](technical-requirements.md), which is under review and not yet approved. Exact dependency versions are not selected there (planned: `pyproject.toml` and `uv.lock`, DEC-027) |

If a decision and another project document appear to contradict each other, the inconsistency must be reported and resolved through the change procedure in section 12. It must not be resolved silently.

## 3. Decision Record Format

Every decision record uses the same fields.

| Field | Meaning |
|---|---|
| Identifier and title | The permanent `DEC-nnn` identifier and a short title. |
| Status | One of the statuses defined in section 4. |
| Category | A to D, matching the sections of this document. |
| Source | The Phase 1 development step in which the decision was approved. |
| Context | The need or constraint the decision responds to. |
| Decision | The approved decision. |
| Rationale | The engineering reason for the decision. |
| Consequences and trade-offs | What the decision costs and what it constrains. |
| Validation approach | How the decision is planned to be verified once implemented. |
| Alternatives considered | Only where the supplied decisions explicitly exclude an alternative. No other alternatives are recorded. |
| Related decisions | Cross-references, where relevant. |

Records carry no dates. Validation approaches describe planned verification. They are not evidence that verification has happened.

## 4. Decision Status Definitions

| Status | Meaning |
|---|---|
| Proposed | Suggested but not yet approved. It must not be implemented. |
| Accepted | Approved as a design decision. Acceptance does not mean the decision has been implemented or verified. |
| Rejected | Considered and explicitly not approved. The record is kept so the reasoning is not lost. |
| Superseded | Replaced by a newer decision. The record names its replacement. |
| Deprecated | No longer applicable and not replaced by another decision. |

All 66 decisions in this register are `Accepted`.

```mermaid
stateDiagram-v2
    [*] --> Proposed : decision suggested
    Proposed --> Accepted : approved
    Proposed --> Rejected : not approved
    Accepted --> Superseded : replaced by a new decision
    Accepted --> Deprecated : no longer applicable
```

## 5. Decision Index

| ID | Title | Category | Status | Source |
|---|---|---|---|---|
| [DEC-001](#dec-001-independent-repositories) | Independent Repositories | A | Accepted | Step 02 |
| [DEC-002](#dec-002-single-business-domain) | Single Business Domain | A | Accepted | Step 02 |
| [DEC-003](#dec-003-four-core-domain-entities) | Four Core Domain Entities | A | Accepted | Step 02 |
| [DEC-004](#dec-004-oop-and-solid) | OOP and SOLID | A | Accepted | Step 02 |
| [DEC-005](#dec-005-layered-architecture) | Layered Architecture | A | Accepted | Step 02 |
| [DEC-006](#dec-006-order-aggregate-root) | Order Aggregate Root | A | Accepted | Step 02 |
| [DEC-007](#dec-007-price-snapshotting) | Price Snapshotting | A | Accepted | Step 02 |
| [DEC-008](#dec-008-confirmed-order-protection) | Confirmed Order Protection | A | Accepted | Step 02 |
| [DEC-009](#dec-009-phase-separation) | Phase Separation | A | Accepted | Step 02 |
| [DEC-010](#dec-010-complexity-control) | Complexity Control | A | Accepted | Step 02 |
| [DEC-011](#dec-011-exact-monetary-calculations) | Exact Monetary Calculations | A | Accepted | Step 02 |
| [DEC-012](#dec-012-synthetic-data) | Synthetic Data | A | Accepted | Step 02 |
| [DEC-013](#dec-013-api-versioning) | API Versioning | B | Accepted | Step 03 |
| [DEC-014](#dec-014-dedicated-state-transition-endpoints) | Dedicated State Transition Endpoints | B | Accepted | Step 03 |
| [DEC-015](#dec-015-nested-orderitem-endpoints) | Nested OrderItem Endpoints | B | Accepted | Step 03 |
| [DEC-016](#dec-016-duplicate-product-prevention) | Duplicate Product Prevention | B | Accepted | Step 03 |
| [DEC-017](#dec-017-price-snapshot-preservation) | Price Snapshot Preservation | B | Accepted | Step 03 |
| [DEC-018](#dec-018-centralized-api-error-contract) | Centralized API Error Contract | B | Accepted | Step 03 |
| [DEC-019](#dec-019-single-application-currency) | Single Application Currency | B | Accepted | Step 03 |
| [DEC-020](#dec-020-behaviour-oriented-domain-model) | Behaviour-Oriented Domain Model | B | Accepted | Step 03 |
| [DEC-021](#dec-021-atomic-business-operations) | Atomic Business Operations | B | Accepted | Step 03 |
| [DEC-022](#dec-022-decimal-string-api-representation) | Decimal String API Representation | B | Accepted | Step 03 |
| [DEC-023](#dec-023-put-semantics) | PUT Semantics | B | Accepted | Step 03 |
| [DEC-024](#dec-024-strict-request-fields) | Strict Request Fields | B | Accepted | Step 03 |
| [DEC-025](#dec-025-deferred-advanced-features) | Deferred Advanced Features | B | Accepted | Step 03 |
| [DEC-026](#dec-026-python-version) | Python Version | C | Accepted | Step 04 |
| [DEC-027](#dec-027-uv-dependency-management) | uv Dependency Management | C | Accepted | Step 04 |
| [DEC-028](#dec-028-synchronous-execution) | Synchronous Execution | C | Accepted | Step 04 |
| [DEC-029](#dec-029-sqlalchemy-orm) | SQLAlchemy ORM | C | Accepted | Step 04 |
| [DEC-030](#dec-030-sqlite-database) | SQLite Database | C | Accepted | Step 04 |
| [DEC-031](#dec-031-alembic-migrations) | Alembic Migrations | C | Accepted | Step 04 |
| [DEC-032](#dec-032-integer-monetary-storage) | Integer Monetary Storage | C | Accepted | Step 04 |
| [DEC-033](#dec-033-decimal-domain-arithmetic) | Decimal Domain Arithmetic | C | Accepted | Step 04 |
| [DEC-034](#dec-034-sqlite-concurrency-evaluation) | SQLite Concurrency Evaluation | C | Accepted | Step 04 |
| [DEC-035](#dec-035-configuration-management) | Configuration Management | C | Accepted | Step 04 |
| [DEC-036](#dec-036-utc-timestamps) | UTC Timestamps | C | Accepted | Step 04 |
| [DEC-037](#dec-037-offset-based-pagination) | Offset-Based Pagination | C | Accepted | Step 04 |
| [DEC-038](#dec-038-standard-python-logging) | Standard Python Logging | C | Accepted | Step 04 |
| [DEC-039](#dec-039-automated-testing-stack) | Automated Testing Stack | C | Accepted | Step 04 |
| [DEC-040](#dec-040-ruff-code-quality) | Ruff Code Quality | C | Accepted | Step 04 |
| [DEC-041](#dec-041-mypy-static-type-checking) | mypy Static Type Checking | C | Accepted | Step 04 |
| [DEC-042](#dec-042-docker-integration) | Docker Integration | C | Accepted | Step 04 |
| [DEC-043](#dec-043-github-actions) | GitHub Actions | C | Accepted | Step 04 |
| [DEC-044](#dec-044-integer-resource-identifiers) | Integer Resource Identifiers | C | Accepted | Step 04 |
| [DEC-045](#dec-045-synthetic-seed-and-test-data) | Synthetic Seed and Test Data | C | Accepted | Step 04 |
| [DEC-046](#dec-046-training-configuration-isolation) | Training Configuration Isolation | C | Accepted | Step 04 |
| [DEC-047](#dec-047-explicit-business-safety-limits) | Explicit Business Safety Limits | C | Accepted | Step 04 |
| [DEC-048](#dec-048-independent-release-quality-gates) | Independent Release Quality Gates | C | Accepted | Step 04 |
| [DEC-049](#dec-049-modular-monolith) | Modular Monolith | D | Accepted | Step 05 |
| [DEC-050](#dec-050-inward-dependency-direction) | Inward Dependency Direction | D | Accepted | Step 05 |
| [DEC-051](#dec-051-framework-independent-domain) | Framework-Independent Domain | D | Accepted | Step 05 |
| [DEC-052](#dec-052-protocol-based-contracts) | Protocol-Based Contracts | D | Accepted | Step 05 |
| [DEC-053](#dec-053-domain-specific-repositories) | Domain-Specific Repositories | D | Accepted | Step 05 |
| [DEC-054](#dec-054-unit-of-work-pattern) | Unit of Work Pattern | D | Accepted | Step 05 |
| [DEC-055](#dec-055-explicit-transaction-commits) | Explicit Transaction Commits | D | Accepted | Step 05 |
| [DEC-056](#dec-056-data-mapper-pattern) | Data Mapper Pattern | D | Accepted | Step 05 |
| [DEC-057](#dec-057-framework-independent-application-dtos) | Framework-Independent Application DTOs | D | Accepted | Step 05 |
| [DEC-058](#dec-058-composition-root) | Composition Root | D | Accepted | Step 05 |
| [DEC-059](#dec-059-constructor-based-dependency-injection) | Constructor-Based Dependency Injection | D | Accepted | Step 05 |
| [DEC-060](#dec-060-aggregate-controlled-orderitem-behaviour) | Aggregate-Controlled OrderItem Behaviour | D | Accepted | Step 05 |
| [DEC-061](#dec-061-immediate-sqlite-write-transactions) | Immediate SQLite Write Transactions | D | Accepted | Step 05 |
| [DEC-062](#dec-062-layered-exception-responsibilities) | Layered Exception Responsibilities | D | Accepted | Step 05 |
| [DEC-063](#dec-063-application-factory) | Application Factory | D | Accepted | Step 05 |
| [DEC-064](#dec-064-orderitem-identity-preservation) | OrderItem Identity Preservation | D | Accepted | Step 05 |
| [DEC-065](#dec-065-deferred-strategy-pattern) | Deferred Strategy Pattern | D | Accepted | Step 05 |
| [DEC-066](#dec-066-incremental-file-creation) | Incremental File Creation | D | Accepted | Step 05 |

## 6. Category A: Project Scope and Business Domain

12 decisions, approved in Phase 1, Step 02.

#### DEC-001: Independent Repositories

- **Status:** Accepted | **Category:** A | **Source:** Phase 1, Step 02
- **Context:** The project serves two purposes: an independently usable baseline application, and a separate Claude Code training program built on it.
- **Decision:** Maintain two independent GitHub repositories: `order-management-api` and `claude-code-fastapi-labs`. The first contains the baseline application. The second will contain the training application and educational materials. Do not use nested Git repositories or Git submodules.
- **Rationale:** Each repository keeps its own history, audience and release rhythm. The baseline stays usable without any training material, and the training repository takes an independent copy of a released baseline.
- **Consequences and trade-offs:** Later changes to the baseline do not reach the training repository automatically. The transfer must record the baseline version and source commit. Two repositories must be maintained.
- **Validation approach:** Planned: when the baseline is transferred, the training repository records the baseline version and source commit. Neither repository contains submodules or nested repositories.
- **Alternatives considered:** Nested Git repositories and Git submodules are explicitly excluded.
- **Related decisions:** DEC-009, DEC-046.

#### DEC-002: Single Business Domain

- **Status:** Accepted | **Category:** A | **Source:** Phase 1, Step 02
- **Context:** The baseline application will be reused as the foundation for training exercises.
- **Decision:** Use Retail and Order Management as the single business domain throughout the project and subsequent training.
- **Rationale:** One familiar domain lets participants concentrate on engineering practice and tooling instead of learning a new domain for each exercise. The domain is rich enough to illustrate aggregates, lifecycle rules and money handling.
- **Consequences and trade-offs:** Exercises are limited to what this domain can illustrate.
- **Validation approach:** Planned: review of documentation, seed data and tests confirms that only this domain is used.
- **Related decisions:** DEC-003, DEC-012.

#### DEC-003: Four Core Domain Entities

- **Status:** Accepted | **Category:** A | **Source:** Phase 1, Step 02
- **Context:** The business scenario covers customers, products, orders and order items.
- **Decision:** Use four core entities: Customer, Product, Order and OrderItem. Do not introduce additional domain entities without approval.
- **Rationale:** This is the smallest set that supports the required relationships, the aggregate and price snapshots. It keeps scope under control.
- **Consequences and trade-offs:** Any need outside these four entities requires explicit approval through the change procedure in section 12.
- **Validation approach:** Planned: at each implementation step, a review confirms that the Domain Layer contains only these four entities.
- **Related decisions:** DEC-006, DEC-010.

#### DEC-004: OOP and SOLID

- **Status:** Accepted | **Category:** A | **Source:** Phase 1, Step 02
- **Context:** The baseline must demonstrate professional object-oriented engineering practice.
- **Decision:** Follow Object-Oriented Programming and all five SOLID principles. Use encapsulation, composition and focused responsibilities.
- **Rationale:** Keeping behaviour with data, using small focused classes and depending on abstractions makes the code easier to test and extend, including for Phase 2 features.
- **Consequences and trade-offs:** The design has more classes and abstractions than a procedural one. DEC-010 limits the risk of over-abstraction.
- **Validation approach:** Planned: code review of each implementation step against the SOLID principles. Ruff and mypy support this but cannot prove it.
- **Related decisions:** DEC-005, DEC-010, DEC-020, DEC-052, DEC-059.

#### DEC-005: Layered Architecture

- **Status:** Accepted | **Category:** A | **Source:** Phase 1, Step 02
- **Context:** Business rules must not depend on technical infrastructure or on the HTTP interface.
- **Decision:** Separate business logic, application orchestration, infrastructure and presentation concerns through Layered Architecture.
- **Rationale:** A change to one concern, such as the database or the web framework, then has limited impact on the others. Business logic can be tested without infrastructure.
- **Consequences and trade-offs:** More files and mapping between layers, which is overhead for simple CRUD behaviour.
- **Validation approach:** Planned: dependency direction is reviewed against DEC-050. Domain and application tests run without a database or an HTTP server.
- **Related decisions:** DEC-049, DEC-050, DEC-051.

#### DEC-006: Order Aggregate Root

- **Status:** Accepted | **Category:** A | **Source:** Phase 1, Step 02
- **Context:** An OrderItem has no meaning outside its Order. Order totals, duplicate-product prevention, item limits and confirmation rules all depend on the complete set of items.
- **Decision:** Treat Order as the Aggregate Root for OrderItem. OrderItem modifications must be controlled through the parent Order.
- **Rationale:** A single entry point lets the Order enforce every rule that spans its items, so no code path can leave the order in an inconsistent state.
- **Consequences and trade-offs:** All item changes go through the Order. There is no independent OrderItem repository (DEC-053). Persisting a changed aggregate needs care so that item identity is preserved (DEC-064).
- **Validation approach:** Planned: domain unit tests of Order behaviour, and API integration tests that change items only through nested order endpoints.
- **Related decisions:** DEC-008, DEC-015, DEC-016, DEC-053, DEC-060, DEC-064.

#### DEC-007: Price Snapshotting

- **Status:** Accepted | **Category:** A | **Source:** Phase 1, Step 02
- **Context:** Product prices can change over time, but an order must remain a stable record of the price at which items were added.
- **Decision:** Capture the current product price when adding a product to an order. Future product price changes must not modify existing order item prices.
- **Rationale:** Item subtotals and order totals stay reproducible. This implements business rules BR-06 and BR-15 of `docs/project-context.md`.
- **Consequences and trade-offs:** Each OrderItem stores its own unit price, so an item price can differ from the product's current price. This duplication is intentional.
- **Validation approach:** Planned: tests add an item, change the product price, and confirm that the item price is unchanged. DEC-017 adds the quantity-update case.
- **Related decisions:** DEC-011, DEC-017, DEC-022, DEC-032, DEC-033, DEC-047.

#### DEC-008: Confirmed Order Protection

- **Status:** Accepted | **Category:** A | **Source:** Phase 1, Step 02
- **Context:** A confirmed order is a committed business record.
- **Decision:** Prevent direct modification or deletion of confirmed orders. Order state changes must be controlled through domain behaviour.
- **Rationale:** Keeping the rule inside the Order means no endpoint or service can bypass it.
- **Consequences and trade-offs:** Phase 1 offers no way to reverse a confirmation. Cancellation is reserved for Phase 2 (DEC-009).
- **Validation approach:** Planned: domain unit tests and API tests show that updates, deletion and item changes are rejected for confirmed orders.
- **Related decisions:** DEC-006, DEC-014, DEC-020, DEC-024.

#### DEC-009: Phase Separation

- **Status:** Accepted | **Category:** A | **Source:** Phase 1, Step 02
- **Context:** Phase 2 is a separate Claude Code training project that extends the baseline.
- **Decision:** Reserve advanced business capabilities for Phase 2: discount strategies, cancellation, refund eligibility, inventory management and advanced filtering.
- **Rationale:** A focused baseline is easier to stabilize and leaves meaningful exercises for the training program.
- **Consequences and trade-offs:** The baseline deliberately lacks these capabilities. The design must not block them (extensibility) and must not implement them early (YAGNI).
- **Validation approach:** Planned: review confirms that the baseline contains no discount, cancellation, refund, inventory or advanced filtering code or endpoints.
- **Related decisions:** DEC-001, DEC-025, DEC-046, DEC-065, DEC-066.

#### DEC-010: Complexity Control

- **Status:** Accepted | **Category:** A | **Source:** Phase 1, Step 02
- **Context:** The application must be more than a CRUD demo without becoming an enterprise platform.
- **Decision:** Avoid premature abstraction and overengineering. Apply design patterns only when they solve actual engineering problems. Follow KISS and YAGNI.
- **Rationale:** Unneeded abstractions add reading and maintenance cost, and they weaken the baseline as a teaching example.
- **Consequences and trade-offs:** Some flexibility is added later rather than up front. Reviewers must be able to justify each pattern by the problem it solves.
- **Validation approach:** Planned: reviews of each implementation step check that every abstraction has a present, concrete purpose.
- **Related decisions:** DEC-004, DEC-065, DEC-066.

#### DEC-011: Exact Monetary Calculations

- **Status:** Accepted | **Category:** A | **Source:** Phase 1, Step 02
- **Context:** Binary floating-point numbers cannot represent many decimal amounts exactly.
- **Decision:** Use exact arithmetic for monetary calculations. Do not use binary floating-point arithmetic for money.
- **Rationale:** Prices, subtotals and totals must be exact and predictable.
- **Consequences and trade-offs:** Monetary values need dedicated types and conversions at the API and database boundaries (DEC-022, DEC-032, DEC-033).
- **Validation approach:** Planned: tests use decimal amounts that binary floating point cannot represent exactly. Reviews check that no monetary path uses `float`.
- **Related decisions:** DEC-007, DEC-022, DEC-032, DEC-033.

#### DEC-012: Synthetic Data

- **Status:** Accepted | **Category:** A | **Source:** Phase 1, Step 02
- **Context:** The repository is public and is used for training.
- **Decision:** Use synthetic customer and product data. Real customer information must not be used in source code, fixtures, seed data or training exercises.
- **Rationale:** This protects privacy and avoids publishing personal data in a public repository.
- **Consequences and trade-offs:** Demonstration data is artificial. It needs enough variety to be useful for tests and exercises.
- **Validation approach:** Planned: review of fixtures and seed data before each commit confirms that all data is synthetic.
- **Related decisions:** DEC-002, DEC-045.

## 7. Category B: Functional Requirements

13 decisions, approved in Phase 1, Step 03.

#### DEC-013: API Versioning

- **Status:** Accepted | **Category:** B | **Source:** Phase 1, Step 03
- **Context:** API clients need a stable contract that can evolve.
- **Decision:** Use `/api/v1` as the business API prefix. System and documentation endpoints may remain outside this prefix.
- **Rationale:** A versioned prefix lets a future incompatible change be introduced under a new version without breaking existing clients.
- **Consequences and trade-offs:** All business routes carry the prefix. This decision does not itself specify where the health-check endpoint lives. The functional requirements define it as `GET /health`, outside this prefix, and as an application liveness check only ([functional-requirements.md](functional-requirements.md), FR-SYS-001, section 11.2).
- **Validation approach:** Planned: API tests and the generated OpenAPI documentation confirm that business routes are under `/api/v1`.
- **Related decisions:** DEC-014, DEC-015.

#### DEC-014: Dedicated State Transition Endpoints

- **Status:** Accepted | **Category:** B | **Source:** Phase 1, Step 03
- **Context:** Order status changes carry business meaning and preconditions.
- **Decision:** Use dedicated business endpoints for order state transitions, for example `POST /api/v1/orders/{order_id}/confirm`. Do not allow generic resource updates to change order status directly.
- **Rationale:** An explicit action maps to explicit domain behaviour and its preconditions, such as the rule that an order needs at least one item to be confirmed.
- **Consequences and trade-offs:** Each transition needs its own endpoint.
- **Validation approach:** Planned: API tests confirm that confirmation works only through the dedicated endpoint and that a generic update cannot set status.
- **Alternatives considered:** Generic resource updates that change status are explicitly excluded.
- **Related decisions:** DEC-008, DEC-020, DEC-024.

#### DEC-015: Nested OrderItem Endpoints

- **Status:** Accepted | **Category:** B | **Source:** Phase 1, Step 03
- **Context:** OrderItem is controlled by the Order aggregate (DEC-006).
- **Decision:** Manage order items through nested order endpoints. Do not create an independent top-level OrderItem API.
- **Rationale:** The API shape mirrors the aggregate boundary, so clients cannot reach an item without going through its order.
- **Consequences and trade-offs:** Items cannot be addressed without an order identifier.
- **Validation approach:** Planned: the API exposes no top-level OrderItem route. Item operations are tested through nested routes.
- **Alternatives considered:** An independent top-level OrderItem API is explicitly excluded.
- **Related decisions:** DEC-006, DEC-053, DEC-060.

#### DEC-016: Duplicate Product Prevention

- **Status:** Accepted | **Category:** B | **Source:** Phase 1, Step 03
- **Context:** Adding the same product to an order twice would create ambiguous items and prices.
- **Decision:** Reject duplicate products within the same order. Clients must update the quantity of the existing item instead. Return HTTP 409 for duplicate product conflicts.
- **Rationale:** One item per product keeps subtotals and the price snapshot unambiguous.
- **Consequences and trade-offs:** Clients must check for an existing item and update its quantity.
- **Validation approach:** Planned: domain and API tests add the same product twice and expect a 409 conflict.
- **Related decisions:** DEC-006, DEC-017, DEC-018.

#### DEC-017: Price Snapshot Preservation

- **Status:** Accepted | **Category:** B | **Source:** Phase 1, Step 03
- **Context:** Quantity updates must not change the price at which an item was added.
- **Decision:** Preserve the captured unit price during order item quantity updates. Do not retrieve or apply the current product price during quantity modification.
- **Rationale:** This completes DEC-007: the snapshot holds for the whole life of the item, not only when it is added.
- **Consequences and trade-offs:** A quantity update never reads the Product, which keeps it simple. The item price can stay different from the current product price.
- **Validation approach:** Planned: tests change a product's price after an item is added, update the item's quantity, and check that the unit price is unchanged.
- **Related decisions:** DEC-007, DEC-060.

#### DEC-018: Centralized API Error Contract

- **Status:** Accepted | **Category:** B | **Source:** Phase 1, Step 03
- **Context:** API consumers need predictable error responses, and internals must not leak.
- **Decision:** Use a consistent JSON error response containing an error code, an error message and error details. Do not expose internal exception details, SQL statements or stack traces.
- **Rationale:** One structure is easier for clients to handle and protects internal information, as the Security and Data Policy requires.
- **Consequences and trade-offs:** All failure paths must be mapped to this structure. Handlers are centralized (DEC-062).
- **Validation approach:** Planned: API tests check the error structure for every error class and check that responses contain no SQL or stack trace content.
- **Related decisions:** DEC-016, DEC-061, DEC-062.

#### DEC-019: Single Application Currency

- **Status:** Accepted | **Category:** B | **Source:** Phase 1, Step 03
- **Context:** Multi-currency support is outside Phase 1.
- **Decision:** Use TRY as the single supported currency during Phase 1. Multi-currency support remains outside the approved scope.
- **Rationale:** A single currency removes conversion and rounding complexity from the baseline.
- **Consequences and trade-offs:** Amounts carry no currency selection. Adding currencies later would require a new decision.
- **Validation approach:** Planned: tests and API documentation show TRY as the only currency, and no currency conversion exists.
- **Related decisions:** DEC-011, DEC-032, DEC-047.

#### DEC-020: Behaviour-Oriented Domain Model

- **Status:** Accepted | **Category:** B | **Source:** Phase 1, Step 03
- **Context:** The domain has invariants such as lifecycle rules and calculated totals.
- **Decision:** Implement domain entities with meaningful business behaviour rather than passive data containers. Domain entities must protect their own invariants.
- **Rationale:** Invariants live next to the data they protect, so they apply regardless of which service or endpoint calls the entity.
- **Consequences and trade-offs:** Domain classes are richer and need thorough unit tests. Services contain less business logic.
- **Validation approach:** Planned: domain unit tests check each invariant directly, without a database or an HTTP server.
- **Alternatives considered:** Passive data containers are explicitly excluded.
- **Related decisions:** DEC-004, DEC-006, DEC-051, DEC-056.

#### DEC-021: Atomic Business Operations

- **Status:** Accepted | **Category:** B | **Source:** Phase 1, Step 03
- **Context:** An order and its items are persisted together. A partial failure would leave inconsistent data.
- **Decision:** Order and order item persistence operations must be atomic. Failed operations must not leave partially updated data.
- **Rationale:** This implements business rule BR-11 (transactional consistency) and protects aggregate invariants.
- **Consequences and trade-offs:** Persistence must be coordinated through a transaction boundary (DEC-054) with explicit commit and rollback (DEC-055).
- **Validation approach:** Planned: rollback and transaction tests force failures part-way through an operation and check that no partial data remains.
- **Related decisions:** DEC-054, DEC-055, DEC-061.

#### DEC-022: Decimal String API Representation

- **Status:** Accepted | **Category:** B | **Source:** Phase 1, Step 03
- **Context:** JSON numbers are commonly parsed as binary floating point by clients.
- **Decision:** Represent monetary API values as decimal strings. Preserve monetary precision across request and response boundaries.
- **Rationale:** Strings carry the exact decimal value, so precision is not lost in transit.
- **Consequences and trade-offs:** Clients must parse decimal strings.
- **Validation approach:** Planned: API tests send and receive monetary values and check that precision is preserved in both directions.
- **Related decisions:** DEC-011, DEC-032, DEC-033.

#### DEC-023: PUT Semantics

- **Status:** Accepted | **Category:** B | **Source:** Phase 1, Step 03
- **Context:** Resource updates need a predictable meaning.
- **Decision:** Use PUT for full updates of writable resource fields. System-controlled fields must remain outside writable request contracts.
- **Rationale:** A full-update contract is simple and consistent, and it keeps system-controlled values out of client reach.
- **Consequences and trade-offs:** This decision does not define partial-update behaviour.
- **Validation approach:** Planned: API tests check that PUT replaces writable fields and that system-controlled fields are not writable.
- **Related decisions:** DEC-014, DEC-024.

#### DEC-024: Strict Request Fields

- **Status:** Accepted | **Category:** B | **Source:** Phase 1, Step 03
- **Context:** Clients must not control calculated amounts or order status.
- **Decision:** Reject unknown request fields and attempts to provide system-controlled values. This includes calculated monetary amounts and directly assigned order status.
- **Rationale:** Rejecting such input explicitly is safer than silently ignoring it, and it implements business rule BR-14.
- **Consequences and trade-offs:** Clients with extra fields receive validation errors instead of silent acceptance.
- **Validation approach:** Planned: API tests send unknown fields, calculated amounts and a status value, and expect rejection.
- **Related decisions:** DEC-008, DEC-014, DEC-023.

#### DEC-025: Deferred Advanced Features

- **Status:** Accepted | **Category:** B | **Source:** Phase 1, Step 03
- **Context:** Advanced filtering and inventory management are planned for Phase 2.
- **Decision:** Reserve advanced filtering and inventory management for Phase 2. Do not implement these capabilities prematurely.
- **Rationale:** This keeps the baseline within its approved scope.
- **Consequences and trade-offs:** Phase 1 collections offer only basic pagination (DEC-037). Phase 1 has no stock concept.
- **Validation approach:** Planned: review confirms that no advanced filtering or inventory behaviour exists in the baseline.
- **Related decisions:** DEC-009, DEC-037.

## 8. Category C: Technical Requirements

23 decisions, approved in Phase 1, Step 04.

#### DEC-026: Python Version

- **Status:** Accepted | **Category:** C | **Source:** Phase 1, Step 04
- **Context:** The project needs a Python version for development and runtime. Dependency compatibility with the newest version is not yet known.
- **Decision:** Select Python 3.14. Dependency compatibility must be verified before final environment approval. Do not claim that the complete dependency stack has already been validated.
- **Rationale:** Python 3.14 is the approved target version for the project.
- **Consequences and trade-offs:** The design is approved, but feasibility is **unverified**. If a required dependency is incompatible, the decision must be revisited through section 12.
- **Validation approach:** Planned: install and test the complete dependency stack on Python 3.14 before the environment is approved. This has not been done.
- **Related decisions:** DEC-027, DEC-048.

#### DEC-027: uv Dependency Management

- **Status:** Accepted | **Category:** C | **Source:** Phase 1, Step 04
- **Context:** The project needs a reproducible environment for contributors, CI and Docker.
- **Decision:** Use uv for Python environment and dependency management. Use `pyproject.toml`, `uv.lock` and `.python-version`, and commit these reproducibility files to Git.
- **Rationale:** A lockfile gives every environment the same dependency versions.
- **Consequences and trade-offs:** Contributors need uv. The `.gitignore` rules do not exclude these three files.
- **Validation approach:** Planned: the CI quality gate checks that the lockfile is consistent (DEC-048).
- **Related decisions:** DEC-026, DEC-042, DEC-048.

#### DEC-028: Synchronous Execution

- **Status:** Accepted | **Category:** C | **Source:** Phase 1, Step 04
- **Context:** The persistence layer is SQLite, and asynchronous architecture is outside Phase 1.
- **Decision:** Use synchronous FastAPI, Application Services, repository implementations and SQLAlchemy Sessions.
- **Rationale:** Synchronous code is simpler to read, test and reason about for transactions.
- **Consequences and trade-offs:** The baseline does not demonstrate asynchronous patterns.
- **Validation approach:** Planned: review confirms that no asynchronous database layer is used.
- **Alternatives considered:** Asynchronous architecture is explicitly outside Phase 1 scope.
- **Related decisions:** DEC-029, DEC-054.

#### DEC-029: SQLAlchemy ORM

- **Status:** Accepted | **Category:** C | **Source:** Phase 1, Step 04
- **Context:** The application needs a persistence mechanism that keeps infrastructure concerns out of the domain.
- **Decision:** Use SQLAlchemy 2.0 for persistence implementation. Keep SQLAlchemy dependencies outside the Domain Layer.
- **Rationale:** SQLAlchemy is the approved persistence technology, and confining it to the Infrastructure Layer protects the domain.
- **Consequences and trade-offs:** Domain entities and ORM models are separate (DEC-056), which requires mapping code.
- **Validation approach:** Planned: review confirms that no domain module imports SQLAlchemy.
- **Related decisions:** DEC-051, DEC-054, DEC-056.

#### DEC-030: SQLite Database

- **Status:** Accepted | **Category:** C | **Source:** Phase 1, Step 04
- **Context:** The application is meant for education, local development and controlled demonstrations.
- **Decision:** Use persistent, file-based SQLite storage. Generated runtime databases must not be committed to Git.
- **Rationale:** SQLite needs no separate database server, which keeps local and containerized setup simple.
- **Consequences and trade-offs:** SQLite has limited write concurrency, which DEC-061 addresses. The `.gitignore` rules exclude generated database files.
- **Validation approach:** Planned: persistence tests run against file-based SQLite, and a check confirms that no database file is tracked by Git.
- **Related decisions:** DEC-031, DEC-032, DEC-042, DEC-061.

#### DEC-031: Alembic Migrations

- **Status:** Accepted | **Category:** C | **Source:** Phase 1, Step 04
- **Context:** The database schema must be versioned and reproducible.
- **Decision:** Use Alembic for database schema migration and versioning. Migration files must remain trackable.
- **Rationale:** Versioned migrations make schema changes reviewable and repeatable.
- **Consequences and trade-offs:** Schema changes need a migration.
- **Validation approach:** Planned: migration tests (DEC-039) and the release gate for successful migrations (DEC-048).
- **Related decisions:** DEC-030, DEC-039, DEC-048.

#### DEC-032: Integer Monetary Storage

- **Status:** Accepted | **Category:** C | **Source:** Phase 1, Step 04
- **Context:** SQLite has no exact decimal type, and money must stay exact.
- **Decision:** Store monetary values as integer minor currency units in SQLite. For example, 1250.99 TRY is stored as 125099 kuruş.
- **Rationale:** Integers are exact in storage, comparison and aggregation.
- **Consequences and trade-offs:** Values must be converted between minor units and `Decimal`. This conversion is centralized in the mapping components (DEC-056).
- **Validation approach:** Planned: persistence tests round-trip monetary values, including 1250.99 TRY to 125099 kuruş and back.
- **Related decisions:** DEC-011, DEC-019, DEC-033, DEC-047, DEC-056.

#### DEC-033: Decimal Domain Arithmetic

- **Status:** Accepted | **Category:** C | **Source:** Phase 1, Step 04
- **Context:** Domain logic calculates subtotals and totals.
- **Decision:** Use Python `Decimal` for domain-level monetary calculations. Never convert monetary values through binary floating-point representations.
- **Rationale:** `Decimal` keeps exact decimal arithmetic in the domain.
- **Consequences and trade-offs:** Every boundary must convert explicitly and never through `float`.
- **Validation approach:** Planned: domain tests with decimal amounts, and reviews checking that monetary code does not use `float`.
- **Related decisions:** DEC-011, DEC-022, DEC-032.

#### DEC-034: SQLite Concurrency Evaluation

- **Status:** Accepted | **Category:** C | **Source:** Phase 1, Step 04
- **Context:** Several clients can write to the same SQLite database. Concurrent changes to one order must not break its invariants.
- **Decision:** Evaluate immediate SQLite write transactions as the concurrency control strategy.
- **Rationale:** Starting a write transaction immediately takes the write lock before business state is read. This is the approach chosen for evaluation.
- **Consequences and trade-offs:** The decision records the evaluation direction only. It was refined by DEC-061 during Architecture Design (Phase 1, Step 05), which defines how the strategy applies.
- **Validation approach:** Planned: the concurrency tests described under DEC-061.
- **Historical relationship:** DEC-034 is the initial technical decision. DEC-061 refines it. Both records are kept so that the history is preserved. DEC-034 keeps its `Accepted` status because DEC-061 refines it and does not replace it.
- **Related decisions:** DEC-061, DEC-054, DEC-021.

#### DEC-035: Configuration Management

- **Status:** Accepted | **Category:** C | **Source:** Phase 1, Step 04
- **Context:** The application needs shared defaults, local overrides and secret-safe configuration.
- **Decision:** Use YAML-based configuration with local and environment overrides. Configuration precedence, from highest to lowest:
  1. Environment variables
  2. `.env`
  3. `config/settings.local.yaml`
  4. `config/settings.yaml`

  Validate configuration using Pydantic Settings.
- **Rationale:** A fixed precedence order makes the effective configuration predictable. Validation catches invalid configuration at startup.
- **Consequences and trade-offs:** `.env` and `config/settings.local.yaml` are excluded from Git by `.gitignore`. `.env.example` stays trackable.
- **Validation approach:** Planned: tests check the precedence order across all four sources and the validation of invalid values.
- **Related decisions:** DEC-047, DEC-058, DEC-063.

#### DEC-036: UTC Timestamps

- **Status:** Accepted | **Category:** C | **Source:** Phase 1, Step 04
- **Context:** Timestamps must be unambiguous across environments.
- **Decision:** Use UTC timestamps throughout the application. Expose timestamps using ISO 8601 representations.
- **Rationale:** A single time zone and a standard format avoid ambiguity.
- **Consequences and trade-offs:** Conversion to local time is the client's responsibility. Timestamp conversion is centralized in the mapping components (DEC-056).
- **Validation approach:** Planned: tests check that stored and exposed timestamps are UTC and ISO 8601.
- **Related decisions:** DEC-038, DEC-056.

#### DEC-037: Offset-Based Pagination

- **Status:** Accepted | **Category:** C | **Source:** Phase 1, Step 04
- **Context:** Collections must not be returned without limit.
- **Decision:** Use offset-based pagination for main resource collections. Approved defaults: default limit 50, maximum limit 100, default ordering by ID ascending. Advanced filtering and sorting remain outside Phase 1.
- **Rationale:** Offset pagination is simple and sufficient for the baseline.
- **Consequences and trade-offs:** Offset pagination can show inconsistent pages when data changes between requests. Sorting options are not offered.
- **Validation approach:** Planned: API tests check the default limit, the maximum limit and the default ordering.
- **Related decisions:** DEC-025, DEC-044.

#### DEC-038: Standard Python Logging

- **Status:** Accepted | **Category:** C | **Source:** Phase 1, Step 04
- **Context:** The application needs diagnostics that work locally and in containers.
- **Decision:** Use Python's standard logging module. Support configurable logging levels, UTC timestamps, request correlation IDs and container-friendly output.
- **Rationale:** The standard library avoids an extra dependency, and correlation IDs allow requests to be traced across log lines.
- **Consequences and trade-offs:** Structured logging features depend on what the standard module offers.
- **Validation approach:** Planned: tests check log levels, UTC timestamps and the presence of correlation IDs.
- **Related decisions:** DEC-036, DEC-042.

#### DEC-039: Automated Testing Stack

- **Status:** Accepted | **Category:** C | **Source:** Phase 1, Step 04
- **Context:** The release depends on automated verification of behaviour, persistence and concurrency.
- **Decision:** Use Pytest, HTTPX and pytest-cov. Support domain unit tests, application unit tests, repository integration tests, API integration tests, migration tests, transaction tests and concurrency tests.
- **Rationale:** These tools cover every test level the project needs.
- **Consequences and trade-offs:** Concurrency and transaction tests are more demanding to write than unit tests.
- **Validation approach:** Planned: each test category is represented in the suite, and the coverage gates in DEC-048 apply.
- **Related decisions:** DEC-048, DEC-059, DEC-061.

#### DEC-040: Ruff Code Quality

- **Status:** Accepted | **Category:** C | **Source:** Phase 1, Step 04
- **Context:** Code style and common errors should be checked automatically.
- **Decision:** Use Ruff for linting and formatting. Configure Ruff through `pyproject.toml`.
- **Rationale:** One tool and one configuration file keep the quality checks simple.
- **Consequences and trade-offs:** Style follows Ruff's rules.
- **Validation approach:** Planned: Ruff lint and format checks run in CI (DEC-048).
- **Related decisions:** DEC-041, DEC-048.

#### DEC-041: mypy Static Type Checking

- **Status:** Accepted | **Category:** C | **Source:** Phase 1, Step 04
- **Context:** Type safety is an engineering principle of the project.
- **Decision:** Use mypy for static type verification. Application source code must use type hints.
- **Rationale:** Type checking finds interface mistakes before runtime and documents intent.
- **Consequences and trade-offs:** All application code needs annotations.
- **Validation approach:** Planned: mypy runs in CI (DEC-048).
- **Related decisions:** DEC-040, DEC-048.

#### DEC-042: Docker Integration

- **Status:** Accepted | **Category:** C | **Source:** Phase 1, Step 04
- **Context:** The application must run consistently on different machines.
- **Decision:** Use Docker and Docker Compose for consistent application execution. Support persistent database volumes, non-root execution, health checks and locked dependencies.
- **Rationale:** Containers give a repeatable runtime, and a volume keeps the SQLite database across restarts.
- **Consequences and trade-offs:** Contributors need Docker for the containerized path. The image must be built from the locked dependencies.
- **Validation approach:** Planned: the release gate includes a successful Docker build and smoke tests (DEC-048).
- **Related decisions:** DEC-027, DEC-030, DEC-038, DEC-048.

#### DEC-043: GitHub Actions

- **Status:** Accepted | **Category:** C | **Source:** Phase 1, Step 04
- **Context:** Quality checks must not depend on any one developer's machine or tool.
- **Decision:** Use GitHub Actions for independent continuous integration and automated quality checks. Claude Code Hooks introduced in Phase 2 must not replace CI quality gates.
- **Rationale:** CI is a neutral, repeatable gate. Hooks help locally but cannot be the authority for release quality.
- **Consequences and trade-offs:** CI configuration must be maintained.
- **Validation approach:** Planned: a workflow runs the quality gates on the repository.
- **Related decisions:** DEC-046, DEC-048.

#### DEC-044: Integer Resource Identifiers

- **Status:** Accepted | **Category:** C | **Source:** Phase 1, Step 04
- **Context:** Resources need identifiers for the API and for persistence.
- **Decision:** Use database-generated positive integer resource identifiers. Domain entities may temporarily have an absent identity before persistence.
- **Rationale:** Integer keys are simple, and database generation avoids identifier logic in the domain.
- **Consequences and trade-offs:** Entities have no identity until they are persisted, so domain code must allow for an absent identifier.
- **Validation approach:** Planned: tests cover entities before and after persistence, and check that identifiers are positive integers.
- **Related decisions:** DEC-037, DEC-056, DEC-064.

#### DEC-045: Synthetic Seed and Test Data

- **Status:** Accepted | **Category:** C | **Source:** Phase 1, Step 04
- **Context:** Tests and demonstrations need repeatable data.
- **Decision:** Use deterministic synthetic test fixtures and repeatable seed-data operations. Keep test databases isolated from development databases.
- **Rationale:** Deterministic data makes tests reproducible, and isolation prevents tests from changing development data.
- **Consequences and trade-offs:** Fixtures must be maintained as the model evolves.
- **Validation approach:** Planned: tests run on their own databases, and seeding the same data twice gives the same result.
- **Related decisions:** DEC-012, DEC-039.

#### DEC-046: Training Configuration Isolation

- **Status:** Accepted | **Category:** C | **Source:** Phase 1, Step 04
- **Context:** The training program uses Claude Code configuration that is not part of the application.
- **Decision:** Keep training-specific files outside the baseline application repository: `CLAUDE.md`, `.claude/`, `.mcp.json` and `labs/`. They will be introduced in the separate Phase 2 repository.
- **Rationale:** The baseline stays a clean application, and the training repository owns the training configuration.
- **Consequences and trade-offs:** The `.gitignore` rules do not enforce this decision, so it relies on review.
- **Validation approach:** Planned: review confirms that none of these paths exist in the baseline repository.
- **Related decisions:** DEC-001, DEC-009, DEC-043.

#### DEC-047: Explicit Business Safety Limits

- **Status:** Accepted | **Category:** C | **Source:** Phase 1, Step 04
- **Context:** Unbounded values can cause abuse and numeric problems.
- **Decision:** Use these approved limits:

  | Limit | Value |
  |---|---|
  | Currency | TRY |
  | Minimum product price | 0.01 TRY |
  | Maximum product price | 999999.99 TRY |
  | Monetary precision | 2 decimal places |
  | Minimum item quantity | 1 |
  | Maximum item quantity | 10000 |
  | Maximum distinct items per order | 100 |

  Configuration may reduce applicable upper limits but must not increase them beyond the supported safety boundaries.
- **Rationale:** Explicit limits make validation concrete and bound the size of calculations and stored values.
- **Consequences and trade-offs:** Requests outside these limits are rejected. The configuration can only tighten the upper limits.
- **Validation approach:** Planned: boundary tests at each limit, and tests that configuration cannot raise a limit above its boundary.
- **Related decisions:** DEC-007, DEC-019, DEC-032, DEC-035.

#### DEC-048: Independent Release Quality Gates

- **Status:** Accepted | **Category:** C | **Source:** Phase 1, Step 04
- **Context:** A release must be validated by automation that does not depend on Claude Code.
- **Decision:** Require automated release validation independently of Claude Code. Approved quality requirements:
  - Consistent dependency lockfile
  - Successful Ruff linting
  - Successful Ruff formatting validation
  - Successful mypy validation
  - Passing automated tests
  - Overall application line coverage of at least 85%
  - Domain layer line coverage of at least 90%
  - Application layer line coverage of at least 90%
  - Verification of all critical business rules
  - Verification of all 51 defined functional acceptance scenarios
  - Successful database migrations
  - Successful transaction and concurrency validation
  - Successful Docker build and smoke tests
  - No unresolved high or critical dependency vulnerabilities

  Branch coverage is measured, without an unapproved numerical branch-coverage threshold.
- **Rationale:** Objective, automated gates make release quality verifiable and repeatable.
- **Consequences and trade-offs:** The 51 baseline acceptance scenarios are documented in section 16 of [functional-requirements.md](functional-requirements.md). They are documented only: none has been implemented as an automated test or executed, and they are a baseline, not the complete future automated test suite (see section 16.6 of that document). The list of critical business rules is defined outside this document. See section 13.
- **Validation approach:** Planned: the gates run in CI (DEC-043). None has run yet.
- **Related decisions:** DEC-027, DEC-031, DEC-039, DEC-040, DEC-041, DEC-042, DEC-043.

## 9. Category D: Architecture Design

18 decisions, approved in Phase 1, Step 05.

#### DEC-049: Modular Monolith

- **Status:** Accepted | **Category:** D | **Source:** Phase 1, Step 05
- **Context:** The application needs a deployment and structure model.
- **Decision:** Use a Modular Monolith rather than microservices. Maintain logical architectural separation within a single deployable application.
- **Rationale:** One deployable unit is simpler to build, test and run, and logical separation keeps the structure clean.
- **Consequences and trade-offs:** The modules cannot be deployed or scaled independently.
- **Validation approach:** Planned: the application builds and runs as one deployable unit.
- **Alternatives considered:** Microservices are explicitly excluded.
- **Related decisions:** DEC-005, DEC-050.

#### DEC-050: Inward Dependency Direction

- **Status:** Accepted | **Category:** D | **Source:** Phase 1, Step 05
- **Context:** The layers of DEC-005 need clear dependency rules.
- **Decision:** Apply inward architectural dependency rules:
  - Domain must not depend on outer layers.
  - Application may depend on Domain.
  - Infrastructure may depend on Domain and Application contracts.
  - Presentation may depend on Application and Domain.
  - The Composition Root connects concrete implementations.
- **Rationale:** Inward dependencies keep the business core free of technical details and make it replaceable at the edges.
- **Consequences and trade-offs:** Contracts that outer layers implement must be placed in inner layers, and wiring is needed in the Composition Root.
- **Validation approach:** Planned: import review confirms that these rules hold in the code.
- **Related decisions:** DEC-005, DEC-051, DEC-052, DEC-058.

#### DEC-051: Framework-Independent Domain

- **Status:** Accepted | **Category:** D | **Source:** Phase 1, Step 05
- **Context:** The Domain Layer holds the business rules.
- **Decision:** Keep the Domain Layer independent of FastAPI, Pydantic, SQLAlchemy and SQLite. Domain entities must use standard Python capabilities.
- **Rationale:** Domain tests need no framework, and the domain survives a change of web or persistence technology.
- **Consequences and trade-offs:** Validation in the domain is written in plain Python, and mapping code is needed at the edges.
- **Validation approach:** Planned: domain modules are checked for framework imports, and domain tests run without those frameworks.
- **Related decisions:** DEC-020, DEC-029, DEC-050, DEC-056.

#### DEC-052: Protocol-Based Contracts

- **Status:** Accepted | **Category:** D | **Source:** Phase 1, Step 05
- **Context:** Inner layers must define contracts that outer layers implement.
- **Decision:** Use Python Protocols for repository and Unit of Work abstractions. Use structural typing where appropriate.
- **Rationale:** Protocols give typed contracts without forcing implementations to inherit from a base class.
- **Consequences and trade-offs:** Conformance is checked by mypy and not at runtime.
- **Validation approach:** Planned: mypy confirms that the implementations satisfy the Protocols.
- **Related decisions:** DEC-053, DEC-054, DEC-059.

#### DEC-053: Domain-Specific Repositories

- **Status:** Accepted | **Category:** D | **Source:** Phase 1, Step 05
- **Context:** Persistence access must follow the aggregate structure.
- **Decision:** Use separate repository contracts for Customer, Product and Order. Do not introduce a generic BaseRepository abstraction. Do not create an independent OrderItem repository contract.
- **Rationale:** Each contract exposes only what its aggregate needs. OrderItem is reached through Order (DEC-006).
- **Consequences and trade-offs:** Some similar methods repeat across repositories.
- **Validation approach:** Planned: review confirms three contracts and no generic base or OrderItem repository.
- **Alternatives considered:** A generic BaseRepository and an independent OrderItem repository are explicitly excluded.
- **Related decisions:** DEC-006, DEC-015, DEC-052.

#### DEC-054: Unit of Work Pattern

- **Status:** Accepted | **Category:** D | **Source:** Phase 1, Step 05
- **Context:** A business operation can touch several repositories and must succeed or fail as one.
- **Decision:** Use the Unit of Work Pattern to coordinate transactional persistence operations. Each Unit of Work owns one SQLAlchemy Session shared by its repository instances.
- **Rationale:** A single Session per Unit of Work gives one transaction boundary for every repository used in an operation.
- **Consequences and trade-offs:** Services work through a Unit of Work. Repositories never open their own sessions.
- **Validation approach:** Planned: integration tests check that repositories in one Unit of Work share a transaction, and that failed work is rolled back.
- **Related decisions:** DEC-021, DEC-052, DEC-055, DEC-061.

#### DEC-055: Explicit Transaction Commits

- **Status:** Accepted | **Category:** D | **Source:** Phase 1, Step 05
- **Context:** Hidden commits make it hard to see where a transaction ends.
- **Decision:** Require explicit transaction commits after successful business operations. Repositories must not independently commit transactions. Automatic commit during context-manager exit is prohibited. Unfinished or failed work must be rolled back.
- **Rationale:** Commit points are visible in the service code, and a failure can never commit by accident.
- **Consequences and trade-offs:** Every service operation must commit deliberately.
- **Validation approach:** Planned: tests check that leaving a Unit of Work without a commit rolls back, and that repositories never commit.
- **Alternatives considered:** Automatic commit on context-manager exit is explicitly prohibited.
- **Related decisions:** DEC-021, DEC-054, DEC-061.

#### DEC-056: Data Mapper Pattern

- **Status:** Accepted | **Category:** D | **Source:** Phase 1, Step 05
- **Context:** Domain entities and database tables have different shapes and different reasons to change.
- **Decision:** Maintain separate domain entities and SQLAlchemy ORM models. Use mapping components to convert between business and persistence representations. Centralize monetary and timestamp conversion responsibilities.
- **Rationale:** Separate models keep the domain free of persistence concerns (DEC-051). One place for conversions avoids scattered, inconsistent handling of money and time.
- **Consequences and trade-offs:** More classes and mapping code than one combined model.
- **Validation approach:** Planned: mapping round-trip tests cover entities, monetary values and timestamps.
- **Related decisions:** DEC-020, DEC-029, DEC-032, DEC-036, DEC-051, DEC-064.

#### DEC-057: Framework-Independent Application DTOs

- **Status:** Accepted | **Category:** D | **Source:** Phase 1, Step 05
- **Context:** Use cases need structured inputs and outputs that do not tie the Application Layer to a framework.
- **Decision:** Use framework-independent Application DTOs where necessary. Prefer standard Python dataclasses for structured use case inputs and outputs. Avoid unnecessary DTO duplication.
- **Rationale:** Dataclasses keep the Application Layer free of web-framework types.
- **Consequences and trade-offs:** The Presentation Layer converts between its own request models and these DTOs.
- **Validation approach:** Planned: review confirms that the Application Layer imports no web-framework types.
- **Related decisions:** DEC-050, DEC-051.

#### DEC-058: Composition Root

- **Status:** Accepted | **Category:** D | **Source:** Phase 1, Step 05
- **Context:** Concrete implementations must be connected somewhere.
- **Decision:** Use a dedicated Composition Root to construct configuration, infrastructure, factories and Application Services. The planned entry points are `app/main.py` and `app/bootstrap.py`. They have not been created.
- **Rationale:** Wiring in one place keeps all other code free of construction logic.
- **Consequences and trade-offs:** The Composition Root depends on every layer. This decision does not define how it relates to the Application Factory (DEC-063).
- **Validation approach:** Planned: review confirms that concrete implementations are instantiated only in the Composition Root.
- **Related decisions:** DEC-035, DEC-050, DEC-059, DEC-063.

#### DEC-059: Constructor-Based Dependency Injection

- **Status:** Accepted | **Category:** D | **Source:** Phase 1, Step 05
- **Context:** Services need repositories and a Unit of Work without creating them.
- **Decision:** Inject repository and Unit of Work abstractions through constructors. Application Services must not directly instantiate concrete persistence implementations.
- **Rationale:** Dependencies are visible in constructors, and tests can supply substitutes.
- **Consequences and trade-offs:** Construction is handled by the Composition Root.
- **Validation approach:** Planned: application unit tests run services with substitute implementations.
- **Related decisions:** DEC-039, DEC-052, DEC-058.

#### DEC-060: Aggregate-Controlled OrderItem Behaviour

- **Status:** Accepted | **Category:** D | **Source:** Phase 1, Step 05
- **Context:** DEC-006 requires that Order controls its items. The design needs a concrete way to change them.
- **Decision:** Manage OrderItem modifications through the Order Aggregate Root. Order items should be externally immutable. The aggregate may replace an item with an updated instance while preserving its identity and price snapshot.
- **Rationale:** Immutable items cannot be altered behind the Order's back, so the Order stays the only place where item rules apply.
- **Consequences and trade-offs:** A change creates a new item instance. Persistence must match instances by identity (DEC-064).
- **Validation approach:** Planned: domain tests check that item changes go through Order and that identity and price snapshot survive a quantity update.
- **Related decisions:** DEC-006, DEC-017, DEC-064.

#### DEC-061: Immediate SQLite Write Transactions

- **Status:** Accepted | **Category:** D | **Source:** Phase 1, Step 05
- **Context:** Two clients can change the same order at the same time. If the second reads business state before it holds the write lock, it can base a decision on data that has already changed. SQLite allows one writer at a time.
- **Decision:** Use immediate SQLite transactions for business write operations:
  - Begin the write transaction **before** reading the business state that determines whether a modification is valid.
  - Use explicit read transactions for consistent reads.
  - Keep transactions short and configure controlled lock waiting.
  - Recognized temporary database lock failures must produce the appropriate HTTP 503 response.

  This decision refines DEC-034. The exact SQLAlchemy implementation remains subject to persistence and concurrency testing.
- **Rationale:** Taking the write lock first means that the state a rule checks cannot change before the change is written. Short transactions and a controlled wait limit contention.
- **Consequences and trade-offs:** Writers are serialized. A request can wait for the lock or fail with 503, and clients may need to retry. Design approval does not guarantee that SQLAlchemy can implement the approach as described.
- **Validation approach:** Planned: persistence and concurrency tests (DEC-039) run competing writers against the same order and check that invariants hold, and that lock failures return 503. These tests decide whether the design is feasible as written.
- **Historical relationship:** DEC-034 evaluated immediate write transactions as a strategy. DEC-061 refines it by specifying how the strategy applies. Both are retained.
- **Related decisions:** DEC-034, DEC-018, DEC-021, DEC-054, DEC-055, DEC-062.

#### DEC-062: Layered Exception Responsibilities

- **Status:** Accepted | **Category:** D | **Source:** Phase 1, Step 05
- **Context:** Different layers see different kinds of failure.
- **Decision:** Separate exception responsibilities across Domain, Application, Infrastructure and Presentation. Domain entities must never raise HTTP-specific exceptions. Infrastructure must translate recognized persistence failures. Presentation exception handlers must produce the centralized API error contract.
- **Rationale:** Each layer handles the failures it understands, and the domain stays independent of HTTP.
- **Consequences and trade-offs:** Failures cross layers through translation, which needs explicit mapping.
- **Validation approach:** Planned: tests check that domain code raises no HTTP exceptions, that persistence failures are translated, and that handlers produce the error contract.
- **Related decisions:** DEC-018, DEC-051, DEC-061.

#### DEC-063: Application Factory

- **Status:** Accepted | **Category:** D | **Source:** Phase 1, Step 05
- **Context:** Tests need isolated application instances with their own configuration.
- **Decision:** Use a FastAPI application factory to support configuration injection, controlled startup and test isolation. Avoid globally shared database sessions and mutable global business state.
- **Rationale:** A factory can create a new configured application per test and per run.
- **Consequences and trade-offs:** Startup is explicit. This decision does not define the relation to the Composition Root files in DEC-058.
- **Validation approach:** Planned: tests create several application instances with different configurations in one process.
- **Related decisions:** DEC-035, DEC-039, DEC-058.

#### DEC-064: OrderItem Identity Preservation

- **Status:** Accepted | **Category:** D | **Source:** Phase 1, Step 05
- **Context:** Persisting a changed Order could be done by replacing all of its items.
- **Decision:** Preserve existing order item identifiers during aggregate updates. Do not delete and recreate every order item when persisting a modified order.
- **Rationale:** Stable identifiers keep item references valid and avoid needless writes.
- **Consequences and trade-offs:** The persistence code must determine which items were added, changed or removed.
- **Validation approach:** Planned: integration tests update an order and check that unchanged and modified items keep their identifiers.
- **Related decisions:** DEC-006, DEC-044, DEC-056, DEC-060.

#### DEC-065: Deferred Strategy Pattern

- **Status:** Accepted | **Category:** D | **Source:** Phase 1, Step 05
- **Context:** Discount calculation is a Phase 2 training exercise.
- **Decision:** Reserve the GoF Strategy Pattern for Phase 2 discount calculation exercises. Do not implement the discount strategy system in the baseline application.
- **Rationale:** The baseline stays simple, and the exercise stays meaningful.
- **Consequences and trade-offs:** Phase 2 adds the pattern to existing code.
- **Validation approach:** Planned: review confirms that no discount strategy code exists in the baseline.
- **Related decisions:** DEC-009, DEC-010.

#### DEC-066: Incremental File Creation

- **Status:** Accepted | **Category:** D | **Source:** Phase 1, Step 05
- **Context:** The project follows controlled incremental development.
- **Decision:** Create application components only when required by an approved implementation step. Do not generate the entire target directory structure with empty placeholder files. Bulk implementation is prohibited.
- **Rationale:** Each step stays small enough to review and validate.
- **Consequences and trade-offs:** The repository's structure grows step by step and is not complete early.
- **Validation approach:** Planned: each step's report lists the files it created, and review checks that no unneeded placeholder files exist.
- **Related decisions:** DEC-009, DEC-010, DEC-046.

## 10. Cross-Decision Relationships

The diagram shows selected relationships only. It does not show all 66 decisions.

```mermaid
flowchart TB
    subgraph MON["Monetary architecture"]
        D007["DEC-007 Price snapshotting"] --> D017["DEC-017 Snapshot preserved on updates"]
        D011["DEC-011 Exact money"] --> D033["DEC-033 Decimal in domain"]
        D033 --> D032["DEC-032 Integer storage"]
        D033 --> D022["DEC-022 Decimal strings in API"]
        D047["DEC-047 Business limits"] --> D032
    end
    subgraph BND["Domain and architectural boundaries"]
        D005["DEC-005 Layered architecture"] --> D050["DEC-050 Inward dependencies"]
        D050 --> D051["DEC-051 Framework-independent domain"]
        D051 --> D056["DEC-056 Data Mapper"]
        D006["DEC-006 Order aggregate root"] --> D060["DEC-060 Aggregate-controlled items"]
        D060 --> D064["DEC-064 Item identity preserved"]
    end
    subgraph TXN["Transactions and concurrency"]
        D021["DEC-021 Atomic operations"] --> D054["DEC-054 Unit of Work"]
        D054 --> D055["DEC-055 Explicit commits"]
        D034["DEC-034 Concurrency evaluation"] -->|"refined by"| D061["DEC-061 Immediate write transactions"]
        D055 --> D061
    end
    subgraph PHS["Phase separation"]
        D009["DEC-009 Phase separation"] --> D025["DEC-025 Deferred features"]
        D009 --> D065["DEC-065 Deferred Strategy Pattern"]
        D001["DEC-001 Independent repositories"] --> D046["DEC-046 Training files isolated"]
        D066["DEC-066 Incremental file creation"] --> D009
    end
    D007 --> D032
    D056 --> D032
    D060 --> D017
    D006 --> D064
```

### 10.1. Monetary Architecture

**Decisions:** DEC-007, DEC-011, DEC-017, DEC-022, DEC-032, DEC-033, DEC-047.

Monetary correctness depends on each layer using a representation that is exact for its purpose:

- **Price snapshot (DEC-007, DEC-017).** An item keeps the price captured when it was added, including across quantity updates. Subtotals and totals therefore never change because a product price changed.
- **Decimal in the domain (DEC-011, DEC-033).** Calculations use `Decimal` and never pass through binary floating point.
- **Decimal strings in the API (DEC-022).** Clients receive exact decimal values, so no precision is lost in JSON.
- **Integer minor units in storage (DEC-032).** SQLite stores whole kuruş, and the mapping components convert in both directions (DEC-056).
- **Limits (DEC-047).** A minimum price of 0.01 TRY, a maximum of 999999.99 TRY and two decimal places keep every value representable at every layer.

No layer converts through `float`. Each boundary has one defined conversion.

### 10.2. Domain and Architectural Boundaries

**Decisions:** DEC-004, DEC-005, DEC-006, DEC-020, DEC-050, DEC-051, DEC-056, DEC-060.

- Behaviour lives in the domain (DEC-004, DEC-020). Order is the aggregate root and the only way to change its items (DEC-006, DEC-060), so rules cannot be bypassed.
- Layers (DEC-005) depend inward (DEC-050), and the domain uses only standard Python (DEC-051).
- The Data Mapper (DEC-056) is what makes that independence workable. It separates domain entities from ORM models, so storage details cannot reach domain code.

Together, these decisions mean the business rules can be tested and changed without a database or a web framework.

### 10.3. Transaction and Concurrency Architecture

**Decisions:** DEC-021, DEC-034, DEC-054, DEC-055, DEC-061.

- **Atomicity (DEC-021).** An operation either persists completely or not at all.
- **Boundary (DEC-054, DEC-055).** A Unit of Work owns one Session and the transaction. Commits are explicit, and anything uncommitted is rolled back.
- **Concurrency (DEC-034, DEC-061).** SQLite allows one writer at a time. DEC-034 chose to evaluate immediate write transactions. DEC-061 refines that choice. The write transaction begins before the business state is read, so a rule is never checked against stale data. Temporary lock failures become HTTP 503.

Atomicity limits the damage of a failure, and immediate write transactions prevent concurrent writers from invalidating each other's checks. The concurrency approach still needs confirmation by tests.

### 10.4. Dependency Management and Testability

**Decisions:** DEC-027, DEC-039, DEC-052, DEC-053, DEC-057, DEC-059, DEC-063.

- **Reproducibility (DEC-027).** `uv.lock` fixes the versions used by developers, CI and Docker.
- **Dependency inversion (DEC-052, DEC-053, DEC-059).** Services depend on Protocol contracts for three aggregate-focused repositories and the Unit of Work, and receive them through constructors.
- **Neutral data shapes (DEC-057).** Dataclass DTOs keep the Application Layer free of framework types.
- **Isolation (DEC-063).** An application factory creates a fresh configured instance for each test.
- **Test levels (DEC-039).** These decisions make unit tests with substitutes, integration tests and concurrency tests possible.

### 10.5. Phase Separation

**Decisions:** DEC-001, DEC-009, DEC-025, DEC-046, DEC-065, DEC-066.

- The baseline contains only Phase 1 capabilities (DEC-009, DEC-025). The Strategy Pattern is held back for the Phase 2 discount exercise (DEC-065).
- Training-specific files live in the separate repository (DEC-001, DEC-046), so the baseline is not shaped by the training tooling.
- Incremental file creation (DEC-066) keeps unapproved structure out of the baseline.

The baseline therefore remains a clean starting point, and the Phase 2 exercises begin from code that does not already contain their solutions.

## 11. Implementation Validation Requirements

**Design approval is not implementation verification.** `Accepted` means that a design was approved. At the time of this document, no decision has been implemented, tested or verified, and no application code exists.

Verification is expected as follows. Each approach is planned and none has been carried out.

| Area | Decisions | Planned verification |
|---|---|---|
| Domain behaviour and invariants | DEC-006, DEC-008, DEC-016, DEC-017, DEC-020, DEC-060 | Domain unit tests |
| Monetary correctness | DEC-007, DEC-011, DEC-022, DEC-032, DEC-033, DEC-047 | Unit tests, mapping round-trip tests, API tests, boundary tests |
| API contract | DEC-013, DEC-014, DEC-015, DEC-018, DEC-023, DEC-024, DEC-037 | API integration tests |
| Persistence and migrations | DEC-029, DEC-030, DEC-031, DEC-044, DEC-056, DEC-064 | Repository integration tests and migration tests |
| Transactions and concurrency | DEC-021, DEC-034, DEC-054, DEC-055, DEC-061 | Transaction, rollback and concurrency tests |
| Architecture and dependencies | DEC-005, DEC-050, DEC-051, DEC-052, DEC-053, DEC-057, DEC-058, DEC-059 | Code review and import review, mypy, application unit tests with substitutes |
| Tooling and release | DEC-027, DEC-040, DEC-041, DEC-042, DEC-043, DEC-048 | The CI quality gates listed in DEC-048 |
| Scope and repository boundaries | DEC-001, DEC-009, DEC-025, DEC-046, DEC-065, DEC-066 | Review at each step and at release |

Items that remain explicitly open:

- **DEC-026:** Python 3.14 compatibility of the complete dependency stack is unverified.
- **DEC-061:** the exact SQLAlchemy implementation of immediate write transactions is subject to persistence and concurrency testing.
- **DEC-048:** none of the release gates has been run.

## 12. Decision Change Management

Decisions change only through this procedure:

1. Identify the existing decision.
2. Explain the reason for changing it.
3. Evaluate the affected requirements and architectural components.
4. Request explicit approval.
5. Create a new decision record where necessary.
6. Reference the original decision.
7. Update the original decision's status if it has been superseded.
8. Update affected documentation and implementation tasks.
9. Validate the resulting changes.

Rules:

- Historical decision records must not be silently deleted or renumbered.
- Identifiers are permanent and are never reused.
- A superseded decision stays in the register with its status updated and a reference to its replacement.
- No implementation step may rely on an unapproved change.

Status definitions and the lifecycle diagram are in section 4.

## 13. References to Planned Project Documentation

The following items are referred to by this register. The status column states which of them exist. A document that exists is not thereby reviewed or approved.

| Item | Referenced by | Status |
|---|---|---|
| `docs/project-context.md` | Sections 2, 7 | Exists |
| `docs/functional-requirements.md` | Section 2, DEC-013, DEC-048 | Exists. Under review: conditional approval only, with open contract questions |
| `docs/architecture.md` | Section 2 | Exists. Under review, not yet approved |
| Technical specification documents (dependency versions, configurations, technical acceptance criteria) | Section 2 | Partly exists as `docs/technical-requirements.md`, which is under review and not yet approved. Exact dependency versions are not selected there |
| The 51 defined functional acceptance scenarios | DEC-048 | Documented in section 16 of `docs/functional-requirements.md` as planned verification. Not implemented as tests and not executed |
| The list of critical business rules | DEC-048 | Defined outside this document. Not part of this repository at the time of writing |
| `claude-code-fastapi-labs` repository | DEC-001, DEC-046 | Planned, not created |
| `app/main.py`, `app/bootstrap.py` | DEC-058 | Planned entry points, not created |
| `pyproject.toml`, `uv.lock`, `.python-version` | DEC-027 | Planned, not created |
| `config/settings.yaml`, `config/settings.local.yaml`, `.env`, `.env.example` | DEC-035 | Planned, not created |
| Alembic migration files | DEC-031 | Planned, not created |
| GitHub Actions workflow | DEC-043 | Planned, not created |
| Docker and Docker Compose files | DEC-042 | Planned, not created |
