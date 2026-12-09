# Order Management API: Implementation Roadmap

> **Document status:** Under Review. This roadmap is a plan, not an authorization.
> No task in this document has been authorized, started or completed. Creating or reviewing this roadmap does not authorize any implementation task.
> Planned file scopes are proposals. Exact file changes must be approved when each task is executed.

## 1. Purpose

This document establishes the controlled implementation roadmap for Phase 1 of the Order Management API. It defines:

- Development stages and implementation tasks, with identifiers.
- Task dependencies and authorization boundaries.
- Acceptance criteria and verification requirements.
- Quality gates, Git checkpoints and progress tracking.
- Blocking conditions and release closure requirements.

The roadmap follows the controlled incremental development approach of DEC-066: components are created only when an approved implementation step requires them, and bulk implementation is prohibited.

## 2. Scope and Document Relationships

| Document | Role |
|---|---|
| [project-context.md](project-context.md) | Business context, scope and methodology |
| [decisions.md](decisions.md) | The 66 approved engineering decisions (`DEC-nnn`) |
| [functional-requirements.md](functional-requirements.md) | 15 business rules, 39 functional requirements, 51 acceptance scenarios, 21 business endpoints and 4 system endpoints, open contract questions |
| [technical-requirements.md](technical-requirements.md) | 79 technical requirements (`TR-GRP-nnn`), release quality gates, open technical questions |
| [architecture.md](architecture.md) | Planned architecture, target directory structure, open architectural questions |
| `tasks.md` (this document) | Implementation roadmap |

Rules:

- Requirements and decisions are referenced by identifier. They are not repeated.
- This document introduces no business requirement, technical requirement or architecture decision.
- Questions that those documents leave open are recorded here as blocking conditions. This document does not resolve them.
- Statuses describe the roadmap, not the quality of any implementation. No implementation exists.

## 3. Roadmap and Authorization Principles

1. **The roadmap is not an authorization.** A task becomes Authorized only through explicit owner approval.
2. **One controlled unit at a time.** Each task ends with an implementation report. The task stops there and waits for owner review.
3. **Reports are not approvals.** A successful report moves a task to Under Review. Only owner acceptance moves it to Closed.
4. **Missing evidence is not success.** A task without a reviewed report is not complete.
5. **Dependencies are enforced.** A dependent task stays Blocked while a dependency is not Closed, unless a specific exception is approved.
6. **Git mutations need approval.** Staging, committing and pushing happen only when explicitly authorized.
7. **Approved decisions are not silently changed.** Conflicts are reported, and decisions change only through the procedure in `decisions.md`.
8. **Stop on blocking problems.** Any blocking inconsistency, failed mandatory check or unresolved question that a task depends on stops the task and is reported.
9. **Tests accompany implementation.** See section 21.
10. **Phase 2 is out of scope.** See section 24.

## 4. Task Identification and Record Format

Identifier formats:

| Kind | Format | Example |
|---|---|---|
| Main stage | `Step nn` | Step 09 |
| Documentation sub-step | `06.nn` | 06.07 |
| Implementation task | `TASK-ss.nn`, where `ss` is the step number | TASK-09.04 |
| Pre-implementation gate item | `PG-nn` | PG-01 |
| Documentation gate | `GATE-DOC` | The closure of Step 06.12 |
| Git checkpoint | `CP-nn` | CP-03 |
| Roadmap issue | `RI-n` | RI-1 |
| Proposed roadmap refinement | `PR-n` | PR-1 |

Task identifier order is a planning convention. Explicit dependencies determine the valid execution order (section 20). Step 08 uses the numbers `TASK-08.01` to `TASK-08.21`, split between Step 08A and Step 08B.

Every task has the following record fields. Task tables carry the per-task fields as columns. The remaining fields are common rules that apply to every task.

| Field | Where it is recorded |
|---|---|
| Task identifier | `ID` column |
| Task title | `Task` column. The title states the objective |
| Status | `Status` column. Every task is Planned in this version |
| Objective | The task title, within the context of the stage objective |
| Dependencies | `Depends on` column. Values are task identifiers or `GATE-DOC` |
| Related decisions and requirements | `Related` column |
| Planned file or component scope | `Planned scope` column. It is a proposal and not an authorization |
| Acceptance criteria | `Acceptance criteria` column |
| Verification method | `Verification` column |
| Completion evidence placeholder | The Task Evidence Register in section 23.3, which is empty |
| Explicit stopping condition | Common rule below |

**Common stopping condition.** Every task stops after its implementation report (section 22.2) and waits for owner review. A task also stops immediately, without further changes, when:

- A listed blocking condition applies.
- A mandatory verification fails.
- An unauthorized file would have to be created or changed.
- An unresolved functional, technical or architectural question affects the task.
- Python 3.14 or another approved technology proves incompatible. The Python version and technology stack change only with owner approval.

**Common stage rules.** Each stage's entry gate is the Closed status of the last task of the previous stage, or `GATE-DOC` for Step 07 (section 20.2). No stage task starts before its entry gate is satisfied. All planned scopes use the target structure in `architecture.md`, section 7, and create only the files an approved task requires (DEC-066).

## 5. Task Lifecycle

| Status | Meaning |
|---|---|
| Planned | Defined in this roadmap and not yet authorized |
| Authorized | The owner has explicitly approved the task and its scope |
| In Progress | Execution has started |
| Under Review | An implementation report has been delivered and awaits owner review |
| Blocked | A dependency, gate or open question prevents execution |
| Rework Required | The owner reviewed the report and requires corrections |
| Closed | The owner reviewed and accepted the task |

Rules:

- A task must not become Authorized without explicit owner approval.
- A successful implementation report moves a task to Under Review, never directly to Closed.
- Rework requires a new owner authorization of its scope.
- A Blocked task returns to its previous status only when the blocking condition is removed.
- Closed is final for the task. Later changes need a new task or a documented change.

### DGM-LIFECYCLE: Task Lifecycle

```mermaid
stateDiagram-v2
    [*] --> Planned
    Planned --> Authorized : owner approval
    Planned --> Blocked : dependency or gate not satisfied
    Authorized --> InProgress : execution starts
    Authorized --> Blocked : blocking condition found
    InProgress --> UnderReview : implementation report delivered
    InProgress --> Blocked : blocking condition found
    Blocked --> Planned : condition removed before authorization
    Blocked --> Authorized : condition removed after authorization
    UnderReview --> Closed : owner accepts
    UnderReview --> ReworkRequired : owner requires corrections
    ReworkRequired --> Authorized : owner authorizes rework scope
    Closed --> [*]
```

In the diagram, `InProgress`, `UnderReview` and `ReworkRequired` are the statuses In Progress, Under Review and Rework Required.

## 6. Phase 1 Stage Overview

The 16 original main development steps are preserved. Step 08 is subdivided into Step 08A and Step 08B. This subdivision is a **proposed scheduling refinement of the original roadmap and is pending roadmap approval (PR-1)**. It does not change any business requirement or architecture decision, and Steps 09 to 16 are not renumbered.

| Step | Development stage | Status | Implementation tasks |
|---|---|---|---:|
| 01 | Local Folder and GitHub Repository Setup | Approved (design) | n/a |
| 02 | Project Scope and Business Domain | Approved (design) | n/a |
| 03 | Functional Requirements | Approved (design) | n/a |
| 04 | Technical Requirements | Approved (design) | n/a |
| 05 | Architecture Design | Approved (design) | n/a |
| 06 | Project Documentation | In progress (section 8) | n/a |
| 07 | Python and uv Environment Setup | Planned | 9 |
| 08 | Domain Layer, Database and ORM Implementation | Planned, subdivided | 21 |
| 08A | Domain Layer Implementation | Planned, pending PR-1 | 9 |
| 08B | Database and ORM Implementation | Planned, pending PR-1 | 12 |
| 09 | Repository Layer Implementation | Planned | 14 |
| 10 | Application Service Layer Implementation | Planned | 9 |
| 11 | FastAPI Router and CRUD Implementation | Planned | 14 |
| 12 | Exception Handling and Validation | Planned | 8 |
| 13 | Unit and Integration Testing | Planned | 15 |
| 14 | Docker Integration | Planned | 11 |
| 15 | Final Application Validation | Planned | 12 |
| 16 | GitHub Repository Closure | Planned | 11 |
| | **Total implementation tasks (Steps 07 to 16)** | | **124** |

Step 08 contributes 9 + 12 = 21 tasks. Step 06 consists of the 12 documentation sub-steps in section 8 and has no `TASK-` identifiers.

### DGM-STAGE: Stage Dependency Sequence

This is the only stage-level dependency diagram. Section 20 refers to it and does not repeat it.

```mermaid
flowchart TB
    A["Steps 01 to 05<br/>Design approved"] --> B["Step 06<br/>Project documentation"]
    B --> G{"Pre-implementation gate<br/>Step 06.11 reconciliation<br/>Step 06.12 baseline"}
    G -->|"GATE-DOC closed"| C7["Step 07<br/>Python and uv environment"]
    C7 --> C8A["Step 08A<br/>Domain layer"]
    C8A --> C8B["Step 08B<br/>Database and ORM"]
    C8B --> C9["Step 09<br/>Repository layer"]
    C9 --> C10["Step 10<br/>Application services"]
    C10 --> C11["Step 11<br/>FastAPI routers and CRUD"]
    C11 --> C12["Step 12<br/>Exception handling and validation"]
    C12 --> C13["Step 13<br/>Unit and integration testing"]
    C13 --> C14["Step 14<br/>Docker integration"]
    C14 --> C15["Step 15<br/>Final application validation"]
    C15 --> C16["Step 16<br/>GitHub repository closure"]
    C16 --> P2["Phase 1 closure approval<br/>then separate Phase 2 repository"]
```

## 7. Pre-implementation Gates

### 7.1. Mandatory Gate

No application implementation (Step 07 and later) starts until every item below is resolved and owner-approved. They are the blocking and review requirements of Step 06.11.

| ID | Gate item | Required outcome |
|---|---|---|
| PG-01 | Outstanding functional API contract questions Q1 to Q13 | Each is resolved through explicit owner approval and recorded in the relevant documents |
| PG-02 | Conflicts between functional and technical requirements | Identified, reported and reconciled through the change management process |
| PG-03 | Missing or incomplete architecture decisions | The open technical questions (OT-1 to OT-10) and architectural questions (AQ-1 to AQ-9) that block early tasks are decided or explicitly scheduled (section 7.3) |
| PG-04 | Stale references across existing documents | Identified and corrected through approved edits |
| PG-05 | Documentation semantic review | The owner reviews and accepts the Step 06.04, 06.05, 06.06 and 06.07 reports |
| PG-06 | Approval of this implementation roadmap | Explicit owner approval, including PR-1 |

The documentation baseline is not final while a blocking functional or architectural question remains unresolved. Python dependency compatibility and implementation-specific feasibility tests remain scheduled for their later tasks (for example TASK-07.05 and TASK-09.11).

### 7.2. Outstanding Functional Contract Questions

Q1 to Q13 in [functional-requirements.md](functional-requirements.md), section 17.4, are open. They are not repeated or answered here. Their topics:

| Question | Topic |
|---|---|
| Q1 | Status and error code when a business limit is exceeded |
| Q2 | Error code for HTTP 405 |
| Q3 | Unknown routes and malformed, zero or negative identifiers |
| Q4 | Structure of `details` entries in error responses |
| Q5 | Omitted optional fields in PUT, and `description` nullability |
| Q6 | `is_active` in PUT |
| Q7 | Response body of the confirm endpoint |
| Q8 | Handling of invalid pagination values |
| Q9 | Whether order collections include `items` |
| Q10 | Which operations change `updated_at` |
| Q11 | Email case preservation, maximum email length and product-name trimming |
| Q12 | Status and error code for non-lock persistence failures during item operations |
| Q13 | Error precedence when several conditions fail |

### 7.3. Questions That Block Specific Tasks

The questions below must be decided before the listed tasks are authorized. This table records dependencies. It does not decide anything. Q1 to Q13 must all be resolved before Step 07 (PG-01). The other questions may be resolved earlier, but no later than the task shown.

| Open question | Source | Latest decision point |
|---|---|---|
| Reduced limits and persisted records (OT-1, AQ-1) | technical, architecture | Before TASK-08.03 |
| Environment variable names, nested overrides and merge behaviour (OT-2) | technical | Before TASK-08.10 |
| Whether `busy_timeout_ms: 5000` is a chosen value (OT-6) | technical | Before TASK-08.10 |
| Dependency security audit tool (OT-4) | technical | Before TASK-07.08 |
| Package boundaries for domain and application coverage (OT-10, AQ-9) | technical, architecture | Before TASK-07.07 |
| Draft-only deletion enforcement location (AQ-2) | architecture | Before TASK-08.07 |
| Email normalization (AQ-6, Q11) | architecture | Before TASK-08.04 |
| `created_at` and `updated_at` ownership (AQ-7, Q10) | architecture | Before TASK-08.04 |
| Exception and status for the 100-item limit (AQ-8, Q1) | architecture | Before TASK-08.01 |
| Order restoration from persisted state (AQ-4) | architecture | Before TASK-09.07 |
| Exact SQLAlchemy mechanism for `BEGIN` and `BEGIN IMMEDIATE` (OT-5, AQ-3) | technical, architecture | TASK-09.11 resolves it by feasibility test, with owner review |
| Application object for `uvicorn app.main:app` (AQ-5) | architecture | Before TASK-11.06 |
| Request correlation header and generation (OT-7) | technical | Before TASK-12.05 |
| Logging formats besides `text` (OT-8) | technical | Before TASK-12.06 |
| Container override of `server.host` (OT-3) | technical | Before TASK-14.01 |
| Migration execution at container startup (OT-9) | technical | Before TASK-14.05 |

## 8. Step 06 — Documentation Completion

| Sub-step | Deliverable | Status |
|---|---|---|
| 06.01 | `.gitignore` | Closed |
| 06.02 | `docs/project-context.md` | Closed |
| 06.03 | `docs/decisions.md` | Closed |
| 06.04 | `docs/functional-requirements.md` | Under Review (conditional approval, open contract questions) |
| 06.05 | `docs/technical-requirements.md` | Under Review (implementation report not yet reviewed by the owner) |
| 06.06 | `docs/architecture.md` | Under Review (implementation report not yet reviewed by the owner) |
| 06.07 | `docs/tasks.md` | Under Review (this document) |
| 06.08 | `README.md` | Planned |
| 06.09 | `CHANGELOG.md` | Planned |
| 06.10 | `LICENSE` | Planned |
| 06.11 | Documentation validation and contract reconciliation | Planned |
| 06.12 | Documentation baseline commit and push | Planned, blocked until 06.11 passes |

Notes:

- Steps 06.05 and 06.06 are not Closed, because owner-approved verification evidence does not exist.
- Step 06.10 is blocked until the owner confirms the license choice and the copyright holder.
- **Step 06.11** must reconcile all gate items PG-01 to PG-06. The blocking contract questions are resolved there only through explicit owner approval. Known reconciliation topics include the open questions, stale cross-references recorded in earlier step reports, and wording differences between documents for the same business rule.
- **Step 06.12** is the first planned Git baseline and stays blocked until documentation validation passes. Its closure is `GATE-DOC`. The commit and the push each need explicit authorization.

## 9. Step 07 — Python and uv Environment Setup

Python 3.14 remains the approved target, subject to compatibility testing (DEC-026). If a compatibility problem exists, stop and request approval before changing the Python version or the technology stack. The stage verifies the Python runtime, uv availability, dependency resolution, lockfile consistency, runtime package imports and development tool execution. None of these has been done.

| ID | Task | Status | Depends on | Related | Planned scope | Acceptance criteria | Verification |
|---|---|---|---|---|---|---|---|
| TASK-07.01 | Local development environment verification | Planned | GATE-DOC | DEC-026, DEC-027, TR-DEP-001 | No file changes | Python, uv, Git and Docker availability and versions are reported. Nothing is installed | Command execution (version queries) |
| TASK-07.02 | Python project initialization using uv | Planned | TASK-07.01 | DEC-027, TR-DEP-001, TR-DEP-002 | `pyproject.toml`, `.python-version`. The files generated by the chosen uv command are approved before execution (RI-5) | Project initialized for the approved Python target. No unapproved file exists. Existing documents are unchanged | Inspection, hash comparison |
| TASK-07.03 | Runtime dependency configuration | Planned | TASK-07.02 | DEC-027, DEC-028, DEC-029, DEC-031, DEC-035, TR-DEP-002, TR-DEP-004 | `pyproject.toml`, `uv.lock` | The runtime packages listed in technical requirements section 5 are declared apart from development packages. The lockfile resolves | Command execution (lock) |
| TASK-07.04 | Development dependency configuration | Planned | TASK-07.02 | DEC-039, DEC-040, DEC-041, TR-DEP-004 | `pyproject.toml`, `uv.lock` | The development packages listed in technical requirements section 5 are declared in a separate group. The lockfile resolves | Command execution (lock) |
| TASK-07.05 | Python 3.14 compatibility verification | Planned | TASK-07.03, TASK-07.04 | DEC-026 | No file changes except approved lockfile updates | All runtime and development packages install and import on Python 3.14. On any incompatibility the task stops and requests approval | Command execution (sync, import checks) |
| TASK-07.06 | Ruff and mypy configuration | Planned | TASK-07.05 | DEC-040, DEC-041 | `pyproject.toml` | Configuration lives in `pyproject.toml`. Ruff linting and formatting checks and mypy run. Rule sets and flags are approved before use | Command execution |
| TASK-07.07 | Pytest and coverage configuration | Planned | TASK-07.05 | DEC-039, DEC-048, TR-TST-001, TR-TST-009 | `pyproject.toml` | Pytest runs. Line and branch coverage is measured. The domain and application coverage scopes are defined (OT-10) | Command execution |
| TASK-07.08 | Dependency security audit tool selection and validation | Planned | TASK-07.04, TASK-07.05 | DEC-043, DEC-048, TR-SEC-009 | `pyproject.toml`, `uv.lock` | The owner approves the tool (OT-4). It runs against the lockfile and reports findings | Command execution, owner approval |
| TASK-07.09 | Environment validation and Git checkpoint | Planned | TASK-07.06, TASK-07.07, TASK-07.08 | DEC-027, DEC-048, TR-DEP-003, TR-DEP-005, TR-DEP-006 | No file changes. Checkpoint CP-01 proposed | The environment reproduces from the lockfile. Tools run. The virtual environment is not tracked. The report states what was verified | Command execution, inspection |

## 10. Step 08A — Domain Layer Implementation

Domain implementation preserves framework independence (DEC-051), OOP and SOLID (DEC-004), encapsulation, an externally immutable OrderItem (DEC-060), Order Aggregate Root ownership (DEC-006), exact Decimal arithmetic (DEC-033), price snapshot preservation (DEC-007), confirmed order protection (DEC-008) and the approved limits (DEC-047). Unit tests are introduced alongside each component. TASK-08.08 consolidates and completes the suite. Unapproved policy behaviour is not finalized.

| ID | Task | Status | Depends on | Related | Planned scope | Acceptance criteria | Verification |
|---|---|---|---|---|---|---|---|
| TASK-08.01 | Domain exception foundation | Planned | TASK-07.09 | DEC-051, DEC-062, TR-SEC-006 | `app/domain/exceptions.py`, unit tests | Framework-independent domain error hierarchy for the approved categories. No `HTTPException`. No new error codes | Unit test, import inspection |
| TASK-08.02 | OrderStatus enum | Planned | TASK-07.09 | DEC-008, DEC-014, BR-13 | `app/domain/enums/order_status.py`, unit tests | Only DRAFT and CONFIRMED exist. No cancellation | Unit test |
| TASK-08.03 | OrderPolicy and safety limits | Planned | TASK-08.01 | DEC-047, BR-02, BR-05, TR-MNY-007 | `app/domain/policies/order_policy.py`, unit tests | Immutable policy. Hard limits (price 0.01 to 999999.99, quantity 1 to 10000, at most 100 items). Configured limits can only reduce them. Persisted-record behaviour is not finalized | Unit test |
| TASK-08.04 | Customer entity | Planned | TASK-08.01 | DEC-003, DEC-020, DEC-051, FR-CUS-001, FR-CUS-004, BR-01 | `app/domain/entities/customer.py`, unit tests | Valid state is protected. `update_profile` behaves as approved. No framework imports. Email handling follows the approved decision | Unit test |
| TASK-08.05 | Product entity | Planned | TASK-08.01, TASK-08.03 | DEC-003, DEC-007, DEC-033, FR-PRD-001, FR-PRD-004, BR-02, BR-04 | `app/domain/entities/product.py`, unit tests | Valid price and state are protected. `change_price` and `set_active` behave as approved. Prices use Decimal | Unit test |
| TASK-08.06 | OrderItem entity | Planned | TASK-08.01, TASK-08.03 | DEC-007, DEC-017, DEC-060, DEC-064, FR-ITM-006, FR-MNY-003, BR-05, BR-06 | `app/domain/entities/order_item.py`, unit tests | Externally immutable. Captured price preserved. Quantity valid. Subtotal exact | Unit test |
| TASK-08.07 | Order Aggregate Root | Planned | TASK-08.02, TASK-08.03, TASK-08.06 | DEC-006, DEC-008, DEC-016, DEC-020, DEC-033, DEC-060, DEC-064, FR-ORD-004, FR-ORD-006, FR-ORD-007, FR-ITM-001, FR-ITM-004, FR-ITM-005, FR-ITM-007, BR-07, BR-08, BR-09, BR-12, BR-13 | `app/domain/entities/order.py`, unit tests | Item add, remove and quantity update with duplicate prevention and the item limit. Total recalculated exactly. Confirmed orders immutable. Empty orders cannot be confirmed. Item identity preserved on replacement. Status, items and total not freely writable | Unit test |
| TASK-08.08 | Domain unit test completion | Planned | TASK-08.04, TASK-08.05, TASK-08.06, TASK-08.07 | DEC-039, DEC-048, TR-TST-002 | `tests/unit/domain/` | Every domain behaviour and invariant is covered, including failure paths. Tests need no FastAPI, Session or database | Unit test, coverage report |
| TASK-08.09 | Domain Layer validation and Git checkpoint | Planned | TASK-08.08 | DEC-050, DEC-051, DEC-048 | No file changes. Checkpoint CP-02 proposed | Domain imports no framework. Tests, Ruff and mypy pass. Domain line coverage is at least 90% | Test run, import inspection, quality commands |

## 11. Step 08B — Database and ORM Implementation

Repository and application service components are not implemented in this stage. The stage verifies the approved configuration precedence, validated settings, SQLite foreign key enforcement, integer monetary storage, unique customer email, composite OrderItem uniqueness, referential integrity, deletion policies, migration reproducibility and isolated test databases.

| ID | Task | Status | Depends on | Related | Planned scope | Acceptance criteria | Verification |
|---|---|---|---|---|---|---|---|
| TASK-08.10 | Configuration models and settings loader | Planned | TASK-08.09 | DEC-035, DEC-047, TR-CFG-001, TR-CFG-002, TR-CFG-003, TR-CFG-004, TR-CFG-005, TR-CFG-006, TR-CFG-007 | `app/infrastructure/configuration/`, `config/settings.yaml`, tests | Precedence is environment variables, `.env`, `settings.local.yaml`, `settings.yaml`. Invalid configuration fails at startup. Limits cannot exceed the hard limits. No secret is committed | Unit test, inspection |
| TASK-08.11 | SQLAlchemy engine and session factory | Planned | TASK-08.10 | DEC-029, DEC-030, DEC-061, TR-DB-001, TR-DB-002, TR-DB-004, TR-DB-007, TR-TRX-002, TR-TRX-003 | `app/infrastructure/persistence/database.py`, tests | Engine built from validated settings. Foreign keys enforced on every connection. A new Session per Unit of Work. No global Session. Development and test databases are separate | Integration test |
| TASK-08.12 | Declarative ORM Base | Planned | TASK-08.11 | DEC-029, DEC-056 | `app/infrastructure/persistence/models/base.py` | Base class without business behaviour | Inspection, mypy |
| TASK-08.13 | CustomerModel | Planned | TASK-08.12 | DEC-030, DEC-036, DEC-044, TR-DB-005, BR-01 | `models/customer_model.py` | Columns match the approved conceptual model. Primary key and unique normalized email constraint | Integration test |
| TASK-08.14 | ProductModel | Planned | TASK-08.12 | DEC-030, DEC-032, DEC-044, TR-MNY-002, TR-DB-005, BR-02 | `models/product_model.py` | Integer `price_minor`. Positive price constraint | Integration test |
| TASK-08.15 | OrderModel | Planned | TASK-08.12, TASK-08.13 | DEC-030, DEC-032, DEC-044, TR-DB-005 | `models/order_model.py` | Valid status constraint, non-negative `total_amount_minor`, customer foreign key | Integration test |
| TASK-08.16 | OrderItemModel | Planned | TASK-08.14, TASK-08.15 | DEC-030, DEC-032, TR-DB-005, BR-05 | `models/order_item_model.py` | Positive quantity and captured price, order and product foreign keys, integer minor units | Integration test |
| TASK-08.17 | Database constraints, relationships and indexes | Planned | TASK-08.13, TASK-08.14, TASK-08.15, TASK-08.16 | DEC-030, TR-DB-004, TR-DB-005, TR-DB-006, BR-01, BR-10 | The model files | All approved constraints present. Composite uniqueness of order and product. Customer to Order Restrict, Product to OrderItem Restrict, Order to OrderItem Cascade. Indexes for foreign keys and lookup fields | Integration test |
| TASK-08.18 | Alembic configuration | Planned | TASK-08.11, TASK-08.12 | DEC-031, TR-DB-003, TR-DB-004 | Alembic configuration and environment files | Alembic uses the validated settings. Foreign key enforcement applies to migration connections | Command execution, inspection |
| TASK-08.19 | Initial database migration | Planned | TASK-08.17, TASK-08.18 | DEC-031, TR-DB-003, TR-DB-006, TR-DB-008 | One migration file | Upgrade from an empty database creates the approved schema. No database file is committed | Migration test |
| TASK-08.20 | Database integrity and migration tests | Planned | TASK-08.19 | DEC-039, DEC-045, TR-DB-004, TR-DB-005, TR-DB-006, TR-DB-007, BR-01, BR-10 | `tests/integration/migrations/`, `tests/integration/repositories/` | Each constraint and deletion policy is exercised on temporary databases. The migration is reproducible and the schema matches the models | Migration test, integration test |
| TASK-08.21 | Persistence foundation validation and Git checkpoint | Planned | TASK-08.20 | DEC-048 | No file changes. Checkpoint CP-03 proposed | All tests, Ruff and mypy pass. No repository or service code exists | Test run, inspection |

## 12. Step 09 — Repository Layer Implementation

Preserved: domain-specific repository contracts (DEC-052, DEC-053), Protocol-based structural typing, separate domain and ORM representations (DEC-056), exact monetary conversion, existing database identity (DEC-064), aggregate restoration, one Session per Unit of Work (DEC-054), explicit commits (DEC-055), rollback and cleanup, immediate SQLite write transactions and explicit read transactions (DEC-061). Repository tests use isolated sessions and temporary databases. No generic repository and no independent OrderItem repository is introduced.

| ID | Task | Status | Depends on | Related | Planned scope | Acceptance criteria | Verification |
|---|---|---|---|---|---|---|---|
| TASK-09.01 | Application exception foundation | Planned | TASK-08.21 | DEC-062, TR-SEC-006 | `app/application/exceptions.py`, unit tests | Framework-independent not found, conflict, persistence and database-unavailable errors. No new error codes | Unit test |
| TASK-09.02 | Repository Protocols | Planned | TASK-09.01, TASK-08.04, TASK-08.05, TASK-08.07 | DEC-052, DEC-053 | `app/application/contracts/*_repository.py` | Three Protocols with the approved conceptual operations. No generic base. No OrderItem repository. Types are domain entities | mypy, inspection |
| TASK-09.03 | Unit of Work and factory contracts | Planned | TASK-09.02 | DEC-054, DEC-055 | `app/application/contracts/unit_of_work.py` | Contract exposes the three repositories, commit and rollback. No automatic commit on scope exit | mypy, inspection |
| TASK-09.04 | Monetary and timestamp mapping | Planned | TASK-08.21 | DEC-032, DEC-033, DEC-036, DEC-056, TR-MNY-002, TR-MNY-003, TR-MNY-005, FR-MNY-002 | `mappers/money_mapper.py`, unit tests | Exact conversion in both directions. No binary floating point. Invalid precision rejected. Largest approved values fit the integer range. Timestamps are UTC | Unit test (precision and boundary) |
| TASK-09.05 | CustomerMapper | Planned | TASK-09.04, TASK-08.04, TASK-08.13 | DEC-056, DEC-044 | `mappers/customer_mapper.py`, tests | Round trip preserves state and identity. Absent identity before persistence is handled | Unit test, integration test |
| TASK-09.06 | ProductMapper | Planned | TASK-09.04, TASK-08.05, TASK-08.14 | DEC-056, DEC-044, FR-MNY-003 | `mappers/product_mapper.py`, tests | Round trip preserves price and identity | Unit test, integration test |
| TASK-09.07 | OrderMapper | Planned | TASK-09.04, TASK-08.07, TASK-08.15, TASK-08.16 | DEC-056, DEC-060, DEC-064, FR-MNY-003 | `mappers/order_mapper.py`, tests | Aggregate restored without replaying operations or bypassing invariants. Item identity and captured prices preserved. Ordinary updates do not delete and recreate items | Unit test, integration test |
| TASK-09.08 | SqlAlchemyCustomerRepository | Planned | TASK-09.02, TASK-09.05, TASK-08.11 | DEC-052, DEC-053, TR-TRX-004, TR-DB-010, FR-CUS-001, FR-CUS-005, BR-01, BR-10 | `repositories/sqlalchemy_customer_repository.py`, tests | Contract operations including `has_orders`. Uses the supplied Session. No commit. Parameterized operations | Integration test |
| TASK-09.09 | SqlAlchemyProductRepository | Planned | TASK-09.02, TASK-09.06, TASK-08.11 | DEC-052, DEC-053, TR-TRX-004, TR-DB-010, FR-PRD-001, FR-PRD-005, BR-10 | `repositories/sqlalchemy_product_repository.py`, tests | Contract operations including `has_order_items`. No commit | Integration test |
| TASK-09.10 | SqlAlchemyOrderRepository | Planned | TASK-09.02, TASK-09.07, TASK-08.11 | DEC-052, DEC-053, DEC-064, TR-TRX-004, FR-ORD-003, FR-ORD-005 | `repositories/sqlalchemy_order_repository.py`, tests | Order and items read consistently. Identity preserved on update. Deletion removes items through the Cascade policy. No commit | Integration test |
| TASK-09.11 | SQLite transaction integration | Planned | TASK-08.11, TASK-09.03 | DEC-034, DEC-054, DEC-061, TR-TRX-006, TR-TRX-007, TR-TRX-008 | `database.py` or the Unit of Work (approved at execution), tests | Reads use explicit read transactions. Writes acquire the write lock before reading state that decides validity. Behaviour proven with independent connections. If the mechanism is not feasible, stop and report (OT-5) | Concurrency test |
| TASK-09.12 | SqlAlchemyUnitOfWork and persistence error translation | Planned | TASK-09.03, TASK-09.08, TASK-09.09, TASK-09.10, TASK-09.11, TASK-09.01 | DEC-054, DEC-055, DEC-062, TR-TRX-001, TR-TRX-002, TR-TRX-004, TR-TRX-005, TR-TRX-007 | `sqlalchemy_unit_of_work.py`, tests | One Session shared by three repositories. Explicit commit only. Unfinished work rolled back and Session closed on exit. Recognized lock failures become the database-unavailable error. Non-lock failures follow the approved decision (Q12) | Integration test, transaction test |
| TASK-09.13 | Repository integration and rollback tests | Planned | TASK-09.12 | DEC-039, DEC-045, TR-TST-003, TR-TST-007, TR-TRX-008, FR-TRX-005 | `tests/integration/repositories/`, `tests/integration/transactions/` | Repository contract behaviour, rollback and cleanup verified on isolated temporary databases | Integration test, transaction test |
| TASK-09.14 | Repository Layer validation and Git checkpoint | Planned | TASK-09.13 | DEC-048, DEC-050 | No file changes. Checkpoint CP-04 proposed | All tests, Ruff and mypy pass. Application layer imports no concrete persistence | Test run, import inspection |

## 13. Step 10 — Application Service Layer

Application Services coordinate use cases, validate cross-aggregate conditions, use domain behaviour, depend on abstractions, manage business transaction boundaries and return framework-independent results. They import no concrete persistence and no HTTP behaviour. There is no independent OrderItemService (DEC-006). No successful result is returned before a required commit succeeds (DEC-055). Test doubles needed by earlier service tasks may be introduced within those tasks' authorized test scope. TASK-10.07 consolidates them and verifies their contracts.

| ID | Task | Status | Depends on | Related | Planned scope | Acceptance criteria | Verification |
|---|---|---|---|---|---|---|---|
| TASK-10.01 | Application DTOs | Planned | TASK-09.14 | DEC-057 | `app/application/dto/` | Framework-independent dataclasses only where a structured input or output is justified. No ORM objects. Response contracts open under Q7 and Q9 are not finalized | Unit test, import inspection |
| TASK-10.02 | CustomerService | Planned | TASK-10.01, TASK-09.03 | DEC-057, DEC-059, FR-CUS-001, FR-CUS-002, FR-CUS-003, FR-CUS-004, FR-CUS-005, BR-01, BR-10 | `customer_service.py`, tests | All customer use cases. Email conflicts and deletion of referenced customers are rejected. Explicit commit through the Unit of Work | Application unit test |
| TASK-10.03 | ProductService | Planned | TASK-10.01, TASK-09.03 | DEC-057, DEC-059, FR-PRD-001, FR-PRD-002, FR-PRD-003, FR-PRD-004, FR-PRD-005, BR-02, BR-10 | `product_service.py`, tests | All product use cases. Deletion of referenced products rejected | Application unit test |
| TASK-10.04 | OrderService — Order operations | Planned | TASK-10.01, TASK-09.03, TASK-08.07 | DEC-006, DEC-059, FR-ORD-001, FR-ORD-002, FR-ORD-003, FR-ORD-004, FR-ORD-005, FR-ORD-007, FR-TRX-004, BR-09, BR-13 | `order_service.py`, tests | Create a draft order for an existing customer. Retrieve, list, update and delete draft orders. Confirmed orders are protected | Application unit test |
| TASK-10.05 | OrderService — OrderItem operations | Planned | TASK-10.04 | DEC-006, DEC-007, DEC-016, DEC-060, FR-ITM-001, FR-ITM-002, FR-ITM-003, FR-ITM-004, FR-ITM-005, FR-ITM-006, FR-ITM-007, FR-TRX-001, FR-TRX-002, FR-TRX-003, BR-04, BR-09 | `order_service.py`, tests | Item use cases through the Order aggregate. Product must exist and be active. Price captured. Duplicate prevented. Totals recalculated atomically | Application unit test |
| TASK-10.06 | OrderService — Confirmation workflow | Planned | TASK-10.05 | DEC-014, DEC-055, DEC-061, FR-ORD-006, FR-TRX-005, FR-TRX-006, BR-09, BR-12 | `order_service.py`, tests | Confirmation runs in a write transaction before reading state. Empty and already confirmed orders are rejected. Result returned only after commit | Application unit test |
| TASK-10.07 | Repository and Unit of Work test doubles | Planned | TASK-10.02, TASK-10.03, TASK-10.06 | DEC-052, DEC-059 | `tests/` test double modules | Reusable doubles satisfy the same behavioural contract tests as the SQLAlchemy implementations | Contract test |
| TASK-10.08 | Application unit test completion | Planned | TASK-10.07 | DEC-039, DEC-048 | `tests/unit/application/` | Every use case and failure path, including rollback, is covered. Application line coverage is at least 90% | Unit test, coverage report |
| TASK-10.09 | Service Layer validation and Git checkpoint | Planned | TASK-10.08 | DEC-048, DEC-050 | No file changes. Checkpoint CP-05 proposed | All tests, Ruff and mypy pass. Services import no concrete persistence or HTTP code | Test run, import inspection |

## 14. Step 11 — FastAPI Router and CRUD Implementation

Only approved API contracts are implemented. The route inventory contains the **21 business endpoints** and **4 documented system and documentation endpoints** in `functional-requirements.md` (sections 5.2, 6.2, 7.2, 8.2 and 11.2). Any framework-generated auxiliary routes are identified separately from these counts. Routers preserve strict request validation (DEC-024), correct HTTP status codes, centralized error responses (DEC-018), Dependency Injection (DEC-059), decimal string monetary representation (DEC-022), system-controlled fields (BR-14) and the approved pagination behaviour (DEC-037). Routers contain no business logic and no database access. API integration tests are introduced alongside each router.

Contract questions that affect individual tasks are listed in section 7.2. A task whose contract depends on an unresolved question stays Blocked.

| ID | Task | Status | Depends on | Related | Planned scope | Acceptance criteria | Verification |
|---|---|---|---|---|---|---|---|
| TASK-11.01 | Pydantic Customer schemas | Planned | TASK-10.09, TASK-10.01 | DEC-023, DEC-024, FR-CUS-001, FR-CUS-004, BR-14 | `presentation/api/schemas/customer_schema.py`, tests | Strict request fields. Response shape per the approved contract | Unit test |
| TASK-11.02 | Pydantic Product schemas | Planned | TASK-10.09, TASK-10.01 | DEC-022, DEC-023, DEC-024, FR-PRD-001, FR-PRD-004, FR-MNY-005 | `schemas/product_schema.py`, tests | Decimal string prices. Invalid precision rejected. Unknown fields rejected | Unit test |
| TASK-11.03 | Pydantic Order and OrderItem schemas | Planned | TASK-10.09, TASK-10.01 | DEC-022, DEC-024, FR-MNY-005, BR-14 | `schemas/order_schema.py`, `schemas/order_item_schema.py`, tests | Calculated values and status are not client-settable. Monetary values serialized with two decimals | Unit test |
| TASK-11.04 | Error schemas and exception handler foundation | Planned | TASK-10.09, TASK-09.01, TASK-08.01 | DEC-018, DEC-062, TR-SEC-006 | `schemas/error_schema.py`, `exception_handlers.py`, tests | Approved error response shape and approved codes only. Internal details never exposed | API integration test |
| TASK-11.05 | Composition Root | Planned | TASK-10.09, TASK-08.10, TASK-08.11, TASK-09.12, TASK-10.02, TASK-10.03, TASK-10.06 | DEC-058, DEC-059, TR-CFG-004, TR-CFG-005 | `app/bootstrap.py`, tests | Constructs settings, engine, Session factory, Unit of Work factory and services. Services receive dependencies | Unit test, inspection |
| TASK-11.06 | FastAPI Application Factory | Planned | TASK-11.05, TASK-11.04 | DEC-063, DEC-028 | `app/main.py`, tests | Factory creates isolated configured applications. Registers handlers. Several instances can coexist in one process | API integration test |
| TASK-11.07 | Dependency providers | Planned | TASK-11.05, TASK-11.06 | DEC-059, DEC-058 | `presentation/api/dependencies.py`, tests | Providers supply services without importing concrete persistence | Import inspection, API integration test |
| TASK-11.08 | Customer Router | Planned | TASK-11.01, TASK-11.04, TASK-11.07 | DEC-013, DEC-037, FR-CUS-001, FR-CUS-002, FR-CUS-003, FR-CUS-004, FR-CUS-005 | `routers/customers.py`, tests | Five approved endpoints, status codes per the functional requirements | API integration test |
| TASK-11.09 | Product Router | Planned | TASK-11.02, TASK-11.04, TASK-11.07 | DEC-013, DEC-037, FR-PRD-001, FR-PRD-002, FR-PRD-003, FR-PRD-004, FR-PRD-005 | `routers/products.py`, tests | Five approved endpoints | API integration test |
| TASK-11.10 | Order Router | Planned | TASK-11.03, TASK-11.04, TASK-11.07 | DEC-013, DEC-014, DEC-037, FR-ORD-001, FR-ORD-002, FR-ORD-003, FR-ORD-004, FR-ORD-005, FR-ORD-006 | `routers/orders.py`, tests | Six approved endpoints including confirm | API integration test |
| TASK-11.11 | OrderItem Router | Planned | TASK-11.10, TASK-11.03 | DEC-015, FR-ITM-001, FR-ITM-002, FR-ITM-003, FR-ITM-004, FR-ITM-005 | `routers/order_items.py`, tests | Five approved nested endpoints | API integration test |
| TASK-11.12 | Health endpoint and OpenAPI validation | Planned | TASK-11.06, TASK-11.08, TASK-11.09, TASK-11.10, TASK-11.11 | DEC-013, FR-SYS-001, FR-SYS-002, FR-SYS-003 | `routers/health.py`, tests | Health, `/docs`, `/redoc` and `/openapi.json` respond. The route inventory shows 21 business and 4 system endpoints. Framework-generated auxiliary routes, if any, are listed apart | API integration test, route inventory |
| TASK-11.13 | API integration test completion | Planned | TASK-11.08, TASK-11.09, TASK-11.10, TASK-11.11, TASK-11.12 | DEC-039, TR-TST-003 | `tests/integration/api/` | All approved endpoints tested through the application factory with isolated databases | API integration test |
| TASK-11.14 | Presentation Layer validation and Git checkpoint | Planned | TASK-11.13 | DEC-048, DEC-050 | No file changes. Checkpoint CP-06 proposed | All tests, Ruff and mypy pass. Routers contain no SQL, Session handling or business logic | Test run, import inspection |

## 15. Step 12 — Exception Handling and Validation

Foundational exceptions and handlers already exist where earlier components require them. This stage completes and verifies the full error handling and logging architecture. It preserves layer-specific exception responsibilities (DEC-062), approved error codes (DEC-018), required HTTP headers, request correlation, UTC logging timestamps (TR-LOG-002) and sensitive data protection (TR-LOG-006). Internal exception details are never exposed to API clients.

| ID | Task | Status | Depends on | Related | Planned scope | Acceptance criteria | Verification |
|---|---|---|---|---|---|---|---|
| TASK-12.01 | Domain exception consistency review | Planned | TASK-11.14, TASK-08.01 | DEC-062 | Review only, corrections by approval | Every domain rule raises the approved category. No framework dependency | Inspection, unit test |
| TASK-12.02 | Application and persistence exception review | Planned | TASK-11.14, TASK-09.12 | DEC-062, TR-TRX-007 | Review only, corrections by approval | Recognized persistence failures translate to application errors. Unrecognized failures are not hidden | Inspection, integration test |
| TASK-12.03 | Centralized API exception handling completion | Planned | TASK-11.04, TASK-12.01, TASK-12.02 | DEC-018, DEC-062, TR-SEC-006 | `exception_handlers.py`, tests | 404, 409, 422, 500 and 503 mapped as approved. Required headers preserved. No new codes | API integration test |
| TASK-12.04 | Request validation and API error contract verification | Planned | TASK-12.03 | DEC-018, DEC-024, TR-SEC-004 | Tests, handler corrections by approval | Validation failures follow the approved error contract | API integration test |
| TASK-12.05 | Request correlation middleware | Planned | TASK-12.06, TASK-11.06 | DEC-038, TR-LOG-003 | `presentation/api/middleware.py`, tests | Each request has a correlation ID that appears in log records. Header handling follows the approved decision (OT-7). Depends on logging configuration (RI-1) | Integration test |
| TASK-12.06 | Centralized logging configuration | Planned | TASK-11.14, TASK-08.10, TASK-11.05 | DEC-036, DEC-038, TR-LOG-001, TR-LOG-002, TR-LOG-005, TR-LOG-006, TR-LOG-007, TR-LOG-008 | `infrastructure/logging/logging_config.py`, `bootstrap.py` wiring, tests | One logging configuration. UTC timestamps. Levels configurable. Standard output. Unexpected exceptions recorded internally. No credentials or sensitive bodies logged | Unit test, integration test |
| TASK-12.07 | Negative scenario and security tests | Planned | TASK-12.03, TASK-12.04, TASK-12.05 | TR-SEC-004, TR-SEC-005, TR-SEC-006, TR-SEC-007, TR-SEC-008 | `tests/integration/api/` | Invalid input, hidden internals, no unrestricted CORS, debug disabled by default | API integration test, inspection |
| TASK-12.08 | Exception handling validation and Git checkpoint | Planned | TASK-12.07 | DEC-048 | No file changes. Checkpoint CP-07 proposed | All tests, Ruff and mypy pass | Test run |

## 16. Step 13 — Unit and Integration Testing

The 51 existing acceptance scenarios are a baseline, not the whole suite. The functional requirements traceability matrix currently shows 10 requirements without existing scenarios, 19 with partial coverage and 10 with no further gap reported. These figures were verified against the current document when this roadmap was created, and TASK-13.01 must verify them again. All existing acceptance identifiers are preserved. Additional tests cover remaining functional and technical requirements (`functional-requirements.md`, section 16.6).

Minimum line coverage: overall application 85%, Domain Layer 90%, Application Layer 90%. Branch coverage is measured without an unapproved numerical threshold (DEC-048). All critical business rules and all 51 baseline scenarios must be verified. All required automated tests must pass.

| ID | Task | Status | Depends on | Related | Planned scope | Acceptance criteria | Verification |
|---|---|---|---|---|---|---|---|
| TASK-13.01 | Test inventory and traceability review | Planned | TASK-12.08 | DEC-048, TR-TST-006 | A review report, no file changes unless approved | Every FR, BR, TR and acceptance scenario is mapped to tests. Coverage gap figures re-verified. Gaps listed | Inspection |
| TASK-13.02 | Deterministic synthetic fixtures | Planned | TASK-13.01 | DEC-012, DEC-045, TR-TST-005, TR-SEC-003 | `tests/fixtures/` | Deterministic synthetic data only | Unit test, inspection |
| TASK-13.03 | Repeatable seed-data operation | Planned | TASK-13.02 | DEC-045, TR-DB-007 | Approved at execution (RI-6) | Seeding twice yields the same result. Synthetic data only. Never touches a test database by accident | Integration test |
| TASK-13.04 | Domain regression tests | Planned | TASK-13.01 | DEC-039, TR-TST-002 | `tests/unit/domain/` | Gaps found by TASK-13.01 for domain behaviour are closed | Unit test |
| TASK-13.05 | Application regression tests | Planned | TASK-13.01 | DEC-039 | `tests/unit/application/` | Gaps for application behaviour are closed | Unit test |
| TASK-13.06 | Repository and Data Mapper tests | Planned | TASK-13.01 | DEC-056, DEC-064, TR-TST-003 | `tests/integration/repositories/` | Mapping and repository gaps closed, including identity and aggregate restoration | Integration test |
| TASK-13.07 | API acceptance tests | Planned | TASK-13.01, TASK-13.02 | DEC-048, TR-TST-006 | `tests/integration/api/` | All 51 baseline scenarios executed and passing | API integration test |
| TASK-13.08 | Transaction atomicity and rollback tests | Planned | TASK-13.01 | DEC-021, DEC-055, FR-TRX-001, FR-TRX-002, FR-TRX-003, FR-TRX-004, FR-TRX-005, TR-TST-007 | `tests/integration/transactions/` | No partial data after failure for each order operation, including deletion and confirmation | Transaction test |
| TASK-13.09 | Concurrent order operation tests | Planned | TASK-13.01 | DEC-061, FR-TRX-006, TR-TRX-006, TR-TRX-007, TR-TRX-008, TR-TST-008 | `tests/integration/transactions/` | Concurrent confirmation and item changes behave as specified. Lock timeout gives the approved 503 contract | Concurrency test |
| TASK-13.10 | Database integrity and migration tests | Planned | TASK-13.01 | DEC-031, TR-DB-003, TR-DB-004, TR-DB-005, TR-DB-006 | `tests/integration/migrations/` | Gaps closed. Migration reproducibility verified | Migration test |
| TASK-13.11 | Monetary precision and boundary tests | Planned | TASK-13.01 | DEC-011, DEC-047, FR-MNY-001, FR-MNY-002, FR-MNY-003, FR-MNY-004, FR-MNY-005, FR-MNY-006, TR-MNY-001, TR-MNY-002, TR-MNY-003, TR-MNY-004, TR-MNY-005, TR-MNY-007 | `tests/` | Boundary values at and beyond all approved limits, two-decimal serialization, no floating point | Unit test, integration test |
| TASK-13.12 | Acceptance coverage gap closure | Planned | TASK-13.04, TASK-13.05, TASK-13.06, TASK-13.07, TASK-13.08, TASK-13.09, TASK-13.10, TASK-13.11 | DEC-048 | `tests/` | Every gap from TASK-13.01 is closed or recorded with an owner decision | Inspection, test run |
| TASK-13.13 | Line and branch coverage analysis | Planned | TASK-13.12 | DEC-048, TR-TST-009 | Coverage report, no file changes | Overall at least 85%, Domain at least 90%, Application at least 90%. Branch coverage reported | Coverage report |
| TASK-13.14 | Static quality and security validation | Planned | TASK-13.13 | DEC-040, DEC-041, TR-SEC-004, TR-SEC-005, TR-SEC-006 | No file changes unless approved | Ruff and mypy pass with zero violations. Security checks pass | Quality commands |
| TASK-13.15 | Complete regression validation and Git checkpoint | Planned | TASK-13.14 | DEC-048, TR-TST-010 | No file changes. Checkpoint CP-08 proposed | The complete suite passes | Full test run |

## 17. Step 14 — Docker Integration

All 12 TR-DCK requirements apply. The stage verifies locked dependency installation, persistent database storage and localhost host-port exposure. Migration failures must prevent normal application startup. Kubernetes and external database services are not introduced.

| ID | Task | Status | Depends on | Related | Planned scope | Acceptance criteria | Verification |
|---|---|---|---|---|---|---|---|
| TASK-14.01 | Dockerfile design and implementation | Planned | TASK-13.15, TASK-07.09 | DEC-042, TR-DCK-001, TR-DCK-002, TR-DCK-003, TR-DCK-004, TR-DEP-007 | `Dockerfile` | Official pinned base image. Locked dependencies. No development dependencies at runtime. The `server.host` override question is decided (OT-3) | Docker build |
| TASK-14.02 | `.dockerignore` | Planned | TASK-14.01 | DEC-042, TR-DCK-009 | `.dockerignore` | `.env`, local overrides, database files and caches are excluded | Inspection, build context check |
| TASK-14.03 | Docker Compose configuration | Planned | TASK-14.01 | DEC-042, TR-DCK-008, TR-DCK-010 | `compose.yaml` | Single-command startup. Host port bound to localhost | Command execution |
| TASK-14.04 | Persistent database volume | Planned | TASK-14.03 | DEC-030, DEC-042, TR-DCK-006, TR-DB-009 | `compose.yaml` | Named volume holds the SQLite data | Container smoke test |
| TASK-14.05 | Migration execution before startup | Planned | TASK-14.01, TASK-08.19 | DEC-031, DEC-042, TR-DCK-011 | Dockerfile or startup mechanism approved at execution (OT-9) | Migrations run before requests are served. A migration failure prevents normal startup | Container smoke test, migration test |
| TASK-14.06 | Non-root execution and volume permissions | Planned | TASK-14.01, TASK-14.04 | DEC-042, TR-DCK-005 | `Dockerfile`, `compose.yaml` | Non-root user can write to the database directory | Container smoke test |
| TASK-14.07 | Container health check | Planned | TASK-14.01, TASK-11.12 | DEC-042, TR-DCK-007, FR-SYS-001 | `Dockerfile` or `compose.yaml` | Health check reports healthy for a running application | Container smoke test |
| TASK-14.08 | Docker build and startup verification | Planned | TASK-14.02, TASK-14.05, TASK-14.06, TASK-14.07 | DEC-042, DEC-048 | No file changes | Build succeeds and the application starts and answers requests | Container smoke test |
| TASK-14.09 | Local and Docker functional parity | Planned | TASK-14.08, TASK-13.15 | DEC-042, TR-DCK-012 | No file changes | The same functional checks pass locally and in the container | Parity test |
| TASK-14.10 | Persistence across container restarts | Planned | TASK-14.08, TASK-14.04 | TR-DB-009, TR-DCK-006 | No file changes | Data created before a restart exists after it | Container smoke test |
| TASK-14.11 | Docker validation and Git checkpoint | Planned | TASK-14.09, TASK-14.10 | DEC-048 | No file changes. Checkpoint CP-09 proposed | All Docker checks pass | Container smoke test |

## 18. Step 15 — Final Application Validation

The GitHub Actions workflow supports the approved quality gates (DEC-043, DEC-048). Local execution of CI commands does not prove that GitHub Actions has passed. Remote CI verification stays in Step 16 unless an earlier push is explicitly authorized (RI-4). macOS compatibility is not claimed without evidence. The release candidate review identifies every unresolved blocking issue.

| ID | Task | Status | Depends on | Related | Planned scope | Acceptance criteria | Verification |
|---|---|---|---|---|---|---|---|
| TASK-15.01 | Functional requirements verification | Planned | TASK-14.11 | DEC-048, TR-TST-006 | Review report | All 39 functional requirements and 15 business rules are traced to passing tests | Inspection, test evidence |
| TASK-15.02 | Technical requirements verification | Planned | TASK-14.11 | DEC-048 | Review report | All 79 technical requirements have a verification result. Verification statuses are updated only by approved edits | Inspection, test evidence |
| TASK-15.03 | Architecture compliance review | Planned | TASK-14.11 | DEC-050, DEC-051, DEC-052, DEC-054, DEC-056 | Review report | Dependency rules, repository contracts and Unit of Work behaviour match `architecture.md` | Import inspection, inspection |
| TASK-15.04 | Complete regression suite | Planned | TASK-15.01 | DEC-039, DEC-048 | No file changes | Complete suite passes | Full test run |
| TASK-15.05 | Coverage quality gates | Planned | TASK-15.04 | DEC-048 | No file changes | Coverage thresholds met | Coverage report |
| TASK-15.06 | Dependency security audit | Planned | TASK-15.04, TASK-07.08 | DEC-043, DEC-048, TR-SEC-009 | No file changes | No unresolved high or critical vulnerabilities | Security audit |
| TASK-15.07 | Windows and Linux compatibility verification | Planned | TASK-15.04 | `technical-requirements.md` section 18 | No file changes | Windows and Linux behaviour verified with evidence. macOS stays unverified unless tested | Command execution |
| TASK-15.08 | GitHub Actions workflow implementation | Planned | TASK-15.05, TASK-15.06, TASK-14.11 | DEC-043, DEC-048, TR-DEP-006 | `.github/workflows/ci.yaml` | The 11 planned checks of technical requirements section 16 are defined. The workflow fails when a mandatory check fails | Inspection |
| TASK-15.09 | Local verification of CI quality commands | Planned | TASK-15.08 | DEC-048 | No file changes | Each CI command passes locally. This is not evidence of remote CI success | Command execution |
| TASK-15.10 | Documentation and README update | Planned | TASK-15.01, TASK-15.02, TASK-15.03 | DEC-048 | `README.md`, other documents by approved edits | Documents describe the implemented application accurately and make no unsupported claim | Inspection |
| TASK-15.11 | Clean environment installation test | Planned | TASK-15.09, TASK-14.11 | DEC-027, TR-DEP-003, TR-DEP-006 | No file changes | A clean checkout installs from the lockfile and runs | Command execution |
| TASK-15.12 | Release candidate review | Planned | TASK-15.07, TASK-15.10, TASK-15.11 | DEC-048 | Review report | Every unresolved blocking issue is listed. Release gates (section 24) are assessed | Inspection |

## 19. Step 16 — GitHub Repository Closure

The Phase 2 repository is not created in this stage. Baseline transfer is handled separately after closure approval.

| ID | Task | Status | Depends on | Related | Planned scope | Acceptance criteria | Verification |
|---|---|---|---|---|---|---|---|
| TASK-16.01 | Final repository safety inspection | Planned | TASK-15.12 | DEC-046, DEC-066 | No file changes | Clean working tree. No Phase 2 artifacts or placeholder files. No generated database or environment files tracked | Inspection |
| TASK-16.02 | Sensitive file and secret exposure review | Planned | TASK-16.01 | DEC-012, DEC-035, TR-SEC-001, TR-SEC-002, TR-CFG-007 | No file changes | No credential, `.env` file or real data in the files to be committed | Inspection |
| TASK-16.03 | CHANGELOG finalization | Planned | TASK-16.02 | DEC-048 | `CHANGELOG.md` | Records the released changes. Contains no future commit hash | Inspection |
| TASK-16.04 | Final release commit | Planned | TASK-16.03 | TR-SEC-010 | Git commit by explicit authorization. Checkpoint CP-10 | Git identity verified. The commit holds only reviewed files | Git inspection |
| TASK-16.05 | GitHub push | Planned | TASK-16.04 | DEC-043 | Remote repository, by explicit authorization | The push is a normal push. No force push | Git inspection |
| TASK-16.06 | GitHub Actions execution verification | Planned | TASK-16.05 | DEC-043, DEC-048 | No file changes | Remote CI passes for the exact release candidate commit. If it fails, release creation is blocked and corrective work needs separate authorization | CI verification |
| TASK-16.07 | Final local and remote commit consistency | Planned | TASK-16.06 | DEC-048 | No file changes | Local and remote commit identifiers match | Git inspection |
| TASK-16.08 | Release tag v1.0.0 | Planned | TASK-16.07, TASK-16.06 | DEC-048 | Git tag, by explicit authorization | The tag references the verified commit | Git inspection |
| TASK-16.09 | GitHub Release creation | Planned | TASK-16.08 | DEC-048 | GitHub release, by explicit authorization | The release uses the tag | Inspection |
| TASK-16.10 | Baseline source commit and release record | Planned | TASK-16.09 | DEC-001 | Release notes and the closure report (RI-3) | Baseline version and source commit recorded, ready for the later transfer | Inspection |
| TASK-16.11 | Phase 1 closure report | Planned | TASK-16.10 | DEC-009, DEC-046 | Report | All stage results, remaining limitations and open items are summarized. The owner decides closure | Owner review |

Before tagging the release:

- All mandatory quality checks must pass.
- The release candidate commit must be verified.
- Local and remote commit identifiers must match.
- Remote CI results must correspond to the exact release candidate commit.
- The release tag must reference that verified commit.

## 20. Task Dependency Model

### 20.1. Rules

- Every dependency is an existing task or a clearly identified gate (`GATE-DOC`).
- No task depends on itself, and no circular dependency exists.
- Domain components precede their persistence consumers, contracts precede concrete implementations, and foundational exceptions precede their consumers.
- Configuration and dependency construction precede API execution. API schemas precede their routers.
- Migration infrastructure precedes migration execution. Logging components precede dependent middleware verification.
- Docker verification follows sufficient application validation.
- Remote CI verification precedes the release tag.
- Task identifier order is a planning convention. Where an identifier order conflicts with a dependency, the dependency decides. Such cases are reported as roadmap issues and do not change the architecture.

### 20.2. Stage Entry Gates

The stage-level sequence is in diagram DGM-STAGE (section 6). The entry gate of each stage is shown below.

| Stage | Entry gate |
|---|---|
| Step 07 | GATE-DOC (Step 06.12 Closed) |
| Step 08A | TASK-07.09 Closed |
| Step 08B | TASK-08.09 Closed |
| Step 09 | TASK-08.21 Closed |
| Step 10 | TASK-09.14 Closed |
| Step 11 | TASK-10.09 Closed |
| Step 12 | TASK-11.14 Closed |
| Step 13 | TASK-12.08 Closed |
| Step 14 | TASK-13.15 Closed |
| Step 15 | TASK-14.11 Closed |
| Step 16 | TASK-15.12 Closed |

### 20.3. Roadmap Issues

These issues were identified while building the roadmap. None changes an approved decision, and none is resolved without owner approval.

| ID | Issue | Handling in this roadmap |
|---|---|---|
| RI-1 | The requested order lists the correlation middleware (12.05) before logging configuration (12.06), but middleware verification needs logging | TASK-12.05 depends on TASK-12.06. Identifiers are not renumbered |
| RI-2 | The Composition Root (TASK-11.05) is built before centralized logging (TASK-12.06) | TASK-12.06 includes the logging wiring in `bootstrap.py`, subject to approval of that modification |
| RI-3 | A release record that contains the final commit hash would require another commit, which would change the tagged commit | TASK-16.10 records the baseline in the release notes and the closure report. Adding it to a repository file needs separate owner approval |
| RI-4 | Remote CI first runs in Step 16, so CI problems appear late | An earlier push needs explicit authorization. The owner may choose to schedule one |
| RI-5 | The uv initialization command can generate files, which may include documentation or sample files that conflict with the planned structure | The command and its generated files are approved before TASK-07.02 runs |
| RI-6 | The delivery form of the repeatable seed-data operation (script, command or fixture loader) is not defined in the approved documents | The form is approved before TASK-13.03 |
| RI-7 | Step 11 schemas use the application DTOs (TASK-10.01), and some response contracts depend on unresolved questions (Q7, Q9) | The tasks stay Blocked until the questions are resolved |
| RI-8 | The coverage scope for the domain and application layers (OT-10) is open, while TASK-07.07 configures coverage early in the roadmap | The decision is a precondition of TASK-07.07 (section 7.3) |

## 21. Incremental Testing Strategy

Tests are introduced alongside implementation and are not postponed to Step 13.

| Component | Early verification | Introduced in |
|---|---|---|
| Domain entities | Domain unit tests | TASK-08.01 to TASK-08.07 |
| Data Mappers | Mapping and precision tests | TASK-09.04 to TASK-09.07 |
| ORM models | Database constraint tests | TASK-08.13 to TASK-08.17, TASK-08.20 |
| Repositories | Repository integration tests | TASK-09.08 to TASK-09.10, TASK-09.13 |
| Unit of Work | Transaction and rollback tests | TASK-09.11, TASK-09.12, TASK-09.13 |
| Application Services | Application unit tests | TASK-10.02 to TASK-10.06, TASK-10.08 |
| API routers | API integration tests | TASK-11.08 to TASK-11.13 |
| Error handlers | Negative HTTP contract tests | TASK-11.04, TASK-12.03, TASK-12.07 |

Step 13 completes the testing programme, closes coverage gaps and performs the full regression validation. If a testing activity needs a component that is not yet available, the dependency is recorded and the verification is completed when the prerequisite exists.

## 22. Task Execution and Reporting Protocol

### 22.1. Standard Execution Protocol

Every implementation task follows this procedure.

**Explore**

1. Verify repository root, branch, HEAD and working tree.
2. Read the relevant documents and identifiers.
3. Inspect only relevant source files.
4. Identify dependencies and potential conflicts.

**Plan**

5. Confirm the authorized task scope.
6. Describe the proposed changes.
7. Identify the relevant acceptance criteria.
8. Identify the required tests and validation.

**Implement**

9. Modify only authorized files.
10. Avoid unrelated refactoring.
11. Preserve architectural boundaries.
12. Introduce only necessary dependencies and components.

**Verify**

13. Execute the relevant tests.
14. Execute the applicable quality checks.
15. Inspect the modified files.
16. Verify that no unauthorized changes occurred.

**Review**

17. Produce a structured implementation report.
18. Report actual verification results.
19. Report blockers, limitations and unresolved questions.
20. Stop and wait for owner approval.

**Commit**

21. Perform Git staging, commit or push only when explicitly authorized.
22. Verify the resulting Git state.

### DGM-WORKFLOW: Standard Task Execution Workflow

```mermaid
flowchart LR
    A["Explore<br/>steps 1 to 4"] --> B["Plan<br/>steps 5 to 8"]
    B --> C["Implement<br/>steps 9 to 12"]
    C --> D["Verify<br/>steps 13 to 16"]
    D --> E["Review<br/>steps 17 to 20"]
    E --> S(("Stop and wait<br/>for owner"))
    S -->|"accepted"| F["Commit<br/>steps 21 and 22<br/>only if authorized"]
    S -->|"rework required"| B
    D -->|"blocker or failed check"| X["Stop and report"]
```

### 22.2. Standard Implementation Report

Every task report contains:

1. Task Identifier and Objective
2. Repository Safety Verification
3. Dependencies Verification
4. Relevant Decisions and Requirements
5. Files Created
6. Files Modified
7. Implementation Summary
8. Acceptance Criterion Results
9. Test Execution Results
10. Static Quality Results
11. Architecture Compliance
12. Git Working Tree Status
13. Scope Compliance
14. Risks and Limitations
15. Outstanding Questions
16. Final Verification Result
17. Stopping Point

Each check is reported as **PASS**, **FAIL**, **NOT RUN** or **NOT APPLICABLE**. A check that was not executed is never reported as PASS. Actual command outputs or concise evidence are included where appropriate.

## 23. Git Checkpoints and Progress Tracking

### 23.1. Git Checkpoints

The first planned Git baseline is Step 06.12 (CP-00). The later checkpoints below are proposals.

| Checkpoint | After | Status |
|---|---|---|
| CP-00 | Step 06.12 documentation baseline | Proposed, blocked until 06.11 passes |
| CP-01 | TASK-07.09 environment setup | Proposed |
| CP-02 | TASK-08.09 Domain Layer | Proposed |
| CP-03 | TASK-08.21 Database and ORM | Proposed |
| CP-04 | TASK-09.14 Repository Layer | Proposed |
| CP-05 | TASK-10.09 Application Service Layer | Proposed |
| CP-06 | TASK-11.14 Presentation Layer | Proposed |
| CP-07 | TASK-12.08 Exception handling | Proposed |
| CP-08 | TASK-13.15 Complete testing | Proposed |
| CP-09 | TASK-14.11 Docker integration | Proposed |
| CP-10 | TASK-16.04 Final release commit, after the release candidate review | Proposed |

Rules:

- A checkpoint task does not automatically stage, commit or push. Verification and reporting come first.
- Git mutations need explicit approval, each time.
- Prohibited without explicit approval: commits, pushes, force pushes, destructive resets, history rewriting, branch changes and deletion of repository files.
- Commit identifiers are recorded only when actual commits exist. No future hash is invented. Currently no commit exists.

### 23.2. Progress Tracking

Progress is tracked at stage level and task level. Percentages, where used, are **task-count metrics** (closed tasks divided by total tasks). They are not effort or time estimates.

| Stage | Tasks | Planned | Authorized | In Progress | Under Review | Blocked | Closed |
|---|---:|---:|---:|---:|---:|---:|---:|
| Step 07 | 9 | 9 | 0 | 0 | 0 | 0 | 0 |
| Step 08A | 9 | 9 | 0 | 0 | 0 | 0 | 0 |
| Step 08B | 12 | 12 | 0 | 0 | 0 | 0 | 0 |
| Step 09 | 14 | 14 | 0 | 0 | 0 | 0 | 0 |
| Step 10 | 9 | 9 | 0 | 0 | 0 | 0 | 0 |
| Step 11 | 14 | 14 | 0 | 0 | 0 | 0 | 0 |
| Step 12 | 8 | 8 | 0 | 0 | 0 | 0 | 0 |
| Step 13 | 15 | 15 | 0 | 0 | 0 | 0 | 0 |
| Step 14 | 11 | 11 | 0 | 0 | 0 | 0 | 0 |
| Step 15 | 12 | 12 | 0 | 0 | 0 | 0 | 0 |
| Step 16 | 11 | 11 | 0 | 0 | 0 | 0 | 0 |
| **Total** | **124** | **124** | **0** | **0** | **0** | **0** | **0** |

- Implementation tasks closed: 0 of 124 (0%, task-count metric).
- Current authorized task: none.
- Documentation sub-steps (section 8): 3 Closed, 4 Under Review, 5 Planned.
- No task is marked Blocked in the table because no task has been authorized. The dependencies and gates in sections 7 and 20 apply when a task is proposed for authorization.
- This roadmap itself remains Under Review until the owner accepts it.

### 23.3. Task Evidence Register

Completion evidence is recorded here when a task is accepted. The register is empty.

| Task | Report reference | Owner acceptance date | Commit identifier |
|---|---|---|---|
| None | No task has been executed under this roadmap | n/a | n/a |

## 24. Release Quality Gates and Phase Boundaries

### 24.1. Release Quality Gates

The gates come from DEC-048 and [technical-requirements.md](technical-requirements.md), section 20. Their explanations are not repeated here. Every gate is Planned and none has run.

| Release gate | Verified by |
|---|---|
| Functional requirements | TASK-15.01 |
| Technical requirements | TASK-15.02 |
| Domain invariants | TASK-08.08, TASK-13.04 |
| Repository integrity | TASK-09.13, TASK-13.06 |
| Transaction atomicity | TASK-13.08 |
| Concurrency | TASK-13.09 |
| Automated tests | TASK-13.15, TASK-15.04 |
| Coverage thresholds | TASK-13.13, TASK-15.05 |
| Static quality | TASK-13.14, TASK-15.09 |
| Migration reproducibility | TASK-08.20, TASK-13.10 |
| Dependency security | TASK-15.06 |
| Docker execution | TASK-14.08, TASK-14.11 |
| Local and container functional parity | TASK-14.09 |
| Documentation consistency | Step 06.11 gate (section 8), TASK-15.10 |
| Remote CI execution | TASK-16.06 |

Conditions that prevent release:

- Any mandatory quality gate has failed or has not run.
- Remote CI has failed or does not correspond to the exact release candidate commit.
- Local and remote commit identifiers differ.
- A blocking functional, technical or architectural question is unresolved.
- A sensitive file or secret is exposed.
- A Phase 2 artifact exists in the baseline.
- A task required by this roadmap is not Closed.

No release may be approved while a mandatory quality gate has failed.

### 24.2. Phase Boundary Protection

The baseline repository must not contain these Phase 2 training artifacts (DEC-046):

- `CLAUDE.md`
- `.claude/`
- `.mcp.json`
- `labs/`

The following capabilities are not implemented in Phase 1 (DEC-009, DEC-025, DEC-065): discount strategies, order cancellation, refund eligibility, inventory management and advanced filtering.

The Phase 2 repository `claude-code-fastapi-labs` remains separate and is not created by this roadmap. Phase 2 may begin only after the baseline release is validated and Phase 1 closure is approved. The baseline transfer must record the baseline version and source commit (DEC-001).

## 25. Roadmap Risks and Change Management

### 25.1. Risks

| Risk | Mitigation |
|---|---|
| Open contract questions delay implementation | They are treated as a hard gate before Step 07 (PG-01) |
| Python 3.14 dependency incompatibility | TASK-07.05 verifies it early and stops for owner approval |
| SQLite immediate-transaction mechanism does not work as designed | TASK-09.11 tests it before the Unit of Work is built, and stops if infeasible |
| Late discovery of CI problems | Local CI command checks in TASK-15.09. Optional earlier push by authorization (RI-4) |
| Large tasks exceed review capacity | Tasks are small, and each ends in a report and owner review (DEC-066) |
| Documentation drift while implementing | Changes follow the change management process, and TASK-15.10 aligns documents |
| Open technical and architectural questions are decided late | Section 7.3 sets the latest decision point for each |
| Context consumption | Tasks read targeted sections only |

### 25.2. Proposed Roadmap Refinements

These are proposals. They are not approved decisions.

| ID | Proposal |
|---|---|
| PR-1 | Subdivide Step 08 into Step 08A and Step 08B |
| PR-2 | Use the task identifier format `TASK-ss.nn` and the task breakdown in this document |
| PR-3 | Use the proposed Git checkpoints CP-01 to CP-10 |
| PR-4 | Use explicit dependencies to override identifier order where they conflict (RI-1) |
| PR-5 | Use the status model of section 5 |

### 25.3. Change Management

Roadmap changes follow this process:

1. Identify the affected stage or task.
2. Explain the reason for the change.
3. Identify the affected decisions and requirements.
4. Evaluate the consequences for dependencies, verification and checkpoints.
5. Obtain explicit owner approval.
6. Update this document.
7. Update any affected documents.
8. Validate consistency.

Rules:

- Existing task identifiers are never reused or silently renumbered. A removed task is marked as withdrawn.
- A change that conflicts with an approved decision follows the decision change procedure in `decisions.md`.
- Resolving an open question is a change and follows the same process.
