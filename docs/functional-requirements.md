# Order Management API: Functional Requirements

> **Document status:** Initial version, created during repository setup, before any application code exists.
> This document specifies approved requirements and contracts. It does not describe implemented functionality.
> The verification status of every requirement and acceptance scenario is **Planned**. No scenario has been executed or passed.

## 1. Purpose

This document consolidates the functional requirements of the Order Management API for Phase 1:

- 39 functional requirements in 7 groups
- 15 core business rules
- 21 business API endpoints and 4 system and documentation endpoints
- Validation rules, API standards and the error response contract
- Business workflows
- 51 functional acceptance scenarios
- A requirements traceability matrix

It states **what** the API must do. How it is built is covered by `docs/decisions.md` and, later, by architecture and technical documents.

## 2. Scope and Document Relationships

| Document | Role | Status |
|---|---|---|
| `docs/project-context.md` | Business context, scope and methodology | Exists |
| `docs/decisions.md` | The 66 approved engineering decisions (`DEC-nnn`) | Exists |
| `docs/functional-requirements.md` | This document | This document |
| `docs/architecture.md` | Component design and class responsibilities | Planned, **not yet created** |
| Technical specification documents | Dependency versions, configuration, technical acceptance criteria | Planned, names and locations to be defined, **not yet created** |

Rules for using this document:

- Decisions are referenced by identifier and are not repeated here.
- Where a contract detail is not approved, it is listed as an **open contract question** in section 17.4. No behaviour has been invented to fill the gap.
- The 51 acceptance scenarios are the approved baseline acceptance suite. They are not a complete future test suite (see section 16.6).
- `docs/decisions.md` (DEC-048, section 13) describes the 51 scenarios as defined outside that document. They are defined in section 16 of this document.

## 3. Requirement Identification Standards

| Item | Format | Count |
|---|---|---:|
| Business rule | `BR-nn` | 15 |
| Functional requirement | `FR-<group>-nnn` | 39 |
| Acceptance criterion | `AC-<group>-nnn` | 51 |
| Engineering decision | `DEC-nnn`, defined in `docs/decisions.md` | 66 |

| Group code | Functional area | FR count | AC count |
|---|---|---:|---:|
| CUS | Customer Management | 5 | 9 |
| PRD | Product Management | 5 | 10 |
| ORD | Order Management | 7 | 14 |
| ITM | OrderItem Management | 7 | 18 |
| MNY | Monetary Calculations | 6 | 0 |
| TRX | Transactional Consistency | 6 | 0 |
| SYS | System Operations | 3 | 0 |
| **Total** | | **39** | **51** |

Conventions:

- Identifiers are permanent. They are never reused, renumbered or silently deleted (see section 18).
- Verification status values: **Planned** means verification is intended and has not been carried out. No other status is used in this document.
- Identifiers repeated in the traceability matrix or in cross-references are references, not new records.
- Example data is synthetic.

## 4. Business Rules

| ID | Business Rule | Related Decisions |
|---|---|---|
| BR-01 | Customer email addresses must be unique. | - |
| BR-02 | Product prices must be greater than zero. | DEC-047 |
| BR-03 | Orders must belong to an existing customer. | - |
| BR-04 | New order items must reference existing, active products. | - |
| BR-05 | Order item quantities must be positive integers. | DEC-047 |
| BR-06 | Product prices must be captured when order items are added. | DEC-007 |
| BR-07 | Order item subtotals must be calculated automatically. | DEC-033 |
| BR-08 | Order totals must be calculated automatically. | DEC-033 |
| BR-09 | Confirmed orders cannot be directly modified or deleted. | DEC-008 |
| BR-10 | Customers and products referenced by existing orders cannot be deleted. | - |
| BR-11 | Order and order item operations must maintain transactional consistency. | DEC-021 |
| BR-12 | An order must contain at least one item before confirmation. | DEC-014 |
| BR-13 | New orders must start in the DRAFT state. | - |
| BR-14 | Clients cannot directly set calculated monetary values or order status. | DEC-024 |
| BR-15 | Updating a product price must not change existing order item prices. | DEC-007, DEC-017 |

### 4.1. Additional Constraints from Approved Decisions

These constraints clarify the rules above. They have no identifiers of their own.

- Customer email uniqueness is case-insensitive.
- Duplicate products within the same order are prohibited (DEC-016).
- Quantity updates must preserve the captured unit price (DEC-017).
- Product availability is checked when a new item is added.
- Existing items remain valid after their product is deactivated.
- OrderItem modifications are controlled through the parent Order (DEC-006, DEC-060).

## 5. Customer Management

### 5.1. Functional Requirements

| ID | Requirement |
|---|---|
| FR-CUS-001 | Create a customer. |
| FR-CUS-002 | Retrieve a collection of customers. |
| FR-CUS-003 | Retrieve a customer by ID. |
| FR-CUS-004 | Update customer information. |
| FR-CUS-005 | Delete a customer. |

### 5.2. API Endpoints

| Method | Endpoint | Success Status |
|---|---|---:|
| POST | `/api/v1/customers` | 201 |
| GET | `/api/v1/customers` | 200 |
| GET | `/api/v1/customers/{customer_id}` | 200 |
| PUT | `/api/v1/customers/{customer_id}` | 200 |
| DELETE | `/api/v1/customers/{customer_id}` | 204 |

### 5.3. Customer Fields

| Field | Client-writable | Notes |
|---|---|---|
| `id` | No | Positive integer, system-controlled |
| `first_name` | Yes | Text |
| `last_name` | Yes | Text |
| `email` | Yes | Text in email format |
| `created_at` | No | ISO 8601 UTC timestamp, system-controlled |
| `updated_at` | No | ISO 8601 UTC timestamp, system-controlled |

### 5.4. Validation Rules

- First name is required and must contain 1 to 100 characters.
- Last name is required and must contain 1 to 100 characters.
- Leading and trailing whitespace is removed.
- Whitespace-only names are rejected.
- Email must have a valid email format.
- Email uniqueness is case-insensitive.
- An email update must not conflict with another customer's email.
- A customer referenced by an existing order cannot be deleted.

### 5.5. Example Request

```json
{
  "first_name": "James",
  "last_name": "Wilson",
  "email": "james.wilson@example.com"
}
```

### 5.6. Example Response

```json
{
  "id": 1,
  "first_name": "James",
  "last_name": "Wilson",
  "email": "james.wilson@example.com",
  "created_at": "2026-12-09T08:00:00Z",
  "updated_at": "2026-12-09T08:00:00Z"
}
```

## 6. Product Management

### 6.1. Functional Requirements

| ID | Requirement |
|---|---|
| FR-PRD-001 | Create a product. |
| FR-PRD-002 | Retrieve a collection of products. |
| FR-PRD-003 | Retrieve a product by ID. |
| FR-PRD-004 | Update product information. |
| FR-PRD-005 | Delete a product. |

### 6.2. API Endpoints

| Method | Endpoint | Success Status |
|---|---|---:|
| POST | `/api/v1/products` | 201 |
| GET | `/api/v1/products` | 200 |
| GET | `/api/v1/products/{product_id}` | 200 |
| PUT | `/api/v1/products/{product_id}` | 200 |
| DELETE | `/api/v1/products/{product_id}` | 204 |

### 6.3. Product Fields

| Field | Client-writable | Notes |
|---|---|---|
| `id` | No | Positive integer, system-controlled |
| `name` | Yes | Text |
| `description` | Yes | Optional text |
| `price` | Yes | Decimal string |
| `is_active` | Yes | Boolean |
| `created_at` | No | ISO 8601 UTC timestamp, system-controlled |
| `updated_at` | No | ISO 8601 UTC timestamp, system-controlled |

### 6.4. Validation Rules

- Product name is required and must contain 1 to 150 characters.
- Description is optional and has a maximum length of 1000 characters.
- Product price must be greater than zero.
- Minimum price is 0.01 TRY. Maximum price is 999999.99 TRY.
- Monetary precision is limited to two decimal places.
- Product availability is represented by `is_active`.
- The default value of `is_active` is `true` when creating a product.
- Product availability can be changed through the PUT endpoint.
- Product name uniqueness is not required.
- Referenced products cannot be deleted.
- Product price updates must not change existing order item price snapshots.

Availability behaviour:

- Deactivating a product prevents it from being added as a **new** order item.
- Deactivation does not invalidate order items that were created earlier.
- Inventory management is outside Phase 1.

### 6.5. Example Request

```json
{
  "name": "Mechanical Keyboard",
  "description": "Wireless mechanical keyboard",
  "price": "1250.00",
  "is_active": true
}
```

### 6.6. Example Response

```json
{
  "id": 1,
  "name": "Mechanical Keyboard",
  "description": "Wireless mechanical keyboard",
  "price": "1250.00",
  "is_active": true,
  "created_at": "2026-12-09T08:00:00Z",
  "updated_at": "2026-12-09T08:00:00Z"
}
```

## 7. Order Management

### 7.1. Functional Requirements

| ID | Requirement |
|---|---|
| FR-ORD-001 | Create a draft order. |
| FR-ORD-002 | Retrieve a collection of orders. |
| FR-ORD-003 | Retrieve an order by ID, including its items. |
| FR-ORD-004 | Update a draft order's customer association. |
| FR-ORD-005 | Delete a draft order and its associated items. |
| FR-ORD-006 | Confirm a draft order. |
| FR-ORD-007 | Calculate the order total automatically. |

### 7.2. API Endpoints

| Method | Endpoint | Success Status |
|---|---|---:|
| POST | `/api/v1/orders` | 201 |
| GET | `/api/v1/orders` | 200 |
| GET | `/api/v1/orders/{order_id}` | 200 |
| PUT | `/api/v1/orders/{order_id}` | 200 |
| DELETE | `/api/v1/orders/{order_id}` | 204 |
| POST | `/api/v1/orders/{order_id}/confirm` | 200 |

### 7.3. Order Fields

| Field | Client-writable | Notes |
|---|---|---|
| `id` | No | Positive integer, system-controlled |
| `customer_id` | Yes | The only writable field for creation and ordinary updates |
| `status` | No | `DRAFT` or `CONFIRMED`, system-controlled |
| `total_amount` | No | Decimal string, calculated |
| `items` | No | Managed through the nested item endpoints (section 8) |
| `created_at` | No | ISO 8601 UTC timestamp, system-controlled |
| `updated_at` | No | ISO 8601 UTC timestamp, system-controlled |

### 7.4. Order Creation Rules

- The referenced customer must exist.
- The initial status is DRAFT.
- The initial total is 0.00.
- A new order initially contains no items.
- Clients cannot assign the initial status or total.

### 7.5. Order Lifecycle

Phase 1 supports exactly two order states: DRAFT and CONFIRMED. The CANCELLED state is reserved for Phase 2, and no cancellation behaviour exists in Phase 1.

```mermaid
stateDiagram-v2
    [*] --> DRAFT : order created
    DRAFT --> DRAFT : change customer, add, update or remove item
    DRAFT --> CONFIRMED : confirm (at least one item required)
    DRAFT --> [*] : order deleted
    note right of CONFIRMED : modification and deletion are denied
```

Operations by state:

| Operation | DRAFT | CONFIRMED |
|---|---|---|
| Retrieve order | Allowed | Allowed |
| Change customer | Allowed | Denied |
| Add item | Allowed | Denied |
| Update item quantity | Allowed | Denied |
| Remove item | Allowed | Denied |
| Delete order | Allowed | Denied |
| Confirm order | Allowed if non-empty | Denied |

### 7.6. Order Confirmation Rules

- The order must exist.
- The order must be in the DRAFT state.
- The order must contain at least one item.
- The transition is performed through the confirmation endpoint.
- A successful operation changes the state to CONFIRMED.
- The operation maintains transactional consistency.
- A confirmed order cannot be confirmed again.

### 7.7. Order Deletion Rules

- Only DRAFT orders can be deleted.
- Associated order items are removed within the same transaction.
- A failed deletion leaves no partial changes.

### 7.8. Example Request

```json
{
  "customer_id": 1
}
```

### 7.9. Example Response

```json
{
  "id": 1,
  "customer_id": 1,
  "status": "DRAFT",
  "total_amount": "0.00",
  "items": [],
  "created_at": "2026-12-09T08:00:00Z",
  "updated_at": "2026-12-09T08:00:00Z"
}
```

### 7.10. Example Response with Items

This is the order from section 7.9 after three units of product 1 are added (see section 8.6).

```json
{
  "id": 1,
  "customer_id": 1,
  "status": "DRAFT",
  "total_amount": "3750.00",
  "items": [
    {
      "id": 1,
      "order_id": 1,
      "product_id": 1,
      "quantity": 3,
      "unit_price": "1250.00",
      "subtotal": "3750.00"
    }
  ],
  "created_at": "2026-12-09T08:00:00Z",
  "updated_at": "2026-12-09T08:05:00Z"
}
```

## 8. OrderItem Management

### 8.1. Functional Requirements

| ID | Requirement |
|---|---|
| FR-ITM-001 | Add a product to a draft order. |
| FR-ITM-002 | Retrieve all items belonging to an order. |
| FR-ITM-003 | Retrieve a specific order item. |
| FR-ITM-004 | Update an order item's quantity. |
| FR-ITM-005 | Remove an item from an order. |
| FR-ITM-006 | Capture the product price when adding an item. |
| FR-ITM-007 | Recalculate item subtotals and order totals. |

### 8.2. API Endpoints

| Method | Endpoint | Success Status |
|---|---|---:|
| POST | `/api/v1/orders/{order_id}/items` | 201 |
| GET | `/api/v1/orders/{order_id}/items` | 200 |
| GET | `/api/v1/orders/{order_id}/items/{item_id}` | 200 |
| PUT | `/api/v1/orders/{order_id}/items/{item_id}` | 200 |
| DELETE | `/api/v1/orders/{order_id}/items/{item_id}` | 204 |

There is no independent top-level OrderItem endpoint (DEC-015).

### 8.3. OrderItem Fields

| Field | Writable on creation | Writable on update | Notes |
|---|---|---|---|
| `id` | No | No | Positive integer, system-controlled |
| `order_id` | No | No | Taken from the endpoint path |
| `product_id` | Yes | No | The product cannot be changed through the quantity update |
| `quantity` | Yes | Yes | Integer |
| `unit_price` | No | No | Captured automatically, decimal string |
| `subtotal` | No | No | Calculated, decimal string |

### 8.4. Validation Rules

- The parent order must exist.
- Modifications require a DRAFT order.
- When adding an item, the referenced product must exist and must be active.
- Quantity must be a strictly positive integer. Minimum is 1 and maximum is 10000.
- The maximum number of distinct items per order is 100.
- Duplicate products within an order are rejected.
- An item must belong to the order identified in the endpoint path.
- Unit price is captured automatically. Subtotal is calculated automatically.
- The order total is recalculated after every item modification.
- Quantity updates preserve the original unit price.
- Removing the last item sets the draft order's total to 0.00.
- All related persistence changes are atomic.
- Existing OrderItem identifiers are preserved during ordinary aggregate updates (DEC-064).

### 8.5. Example Add Item Request

```json
{
  "product_id": 1,
  "quantity": 3
}
```

### 8.6. Example Response

```json
{
  "id": 1,
  "order_id": 1,
  "product_id": 1,
  "quantity": 3,
  "unit_price": "1250.00",
  "subtotal": "3750.00"
}
```

### 8.7. Example Quantity Update Request

```json
{
  "quantity": 5
}
```

The unit price remains unchanged after the update. If the product price has meanwhile changed to 1500.00 (see section 9.4), the response is:

```json
{
  "id": 1,
  "order_id": 1,
  "product_id": 1,
  "quantity": 5,
  "unit_price": "1250.00",
  "subtotal": "6250.00"
}
```

## 9. Monetary Calculations

### 9.1. Functional Requirements

| ID | Requirement |
|---|---|
| FR-MNY-001 | Use exact monetary arithmetic. |
| FR-MNY-002 | Do not use binary floating-point arithmetic for money. |
| FR-MNY-003 | Preserve captured product prices. |
| FR-MNY-004 | Recalculate totals after item modifications. |
| FR-MNY-005 | Reject client-supplied calculated monetary values. |
| FR-MNY-006 | Support a single currency during Phase 1. |

### 9.2. Calculation Rules

```text
subtotal     = quantity * captured_unit_price
total_amount = sum of all item subtotals
```

The total of an empty draft order is 0.00.

### 9.3. Monetary Limits

| Constraint | Value |
|---|---|
| Currency | TRY |
| Minimum product price | 0.01 |
| Maximum product price | 999999.99 |
| Maximum decimal places | 2 |
| Minimum item quantity | 1 |
| Maximum item quantity | 10000 |
| Maximum distinct items | 100 |

These are the approved upper safety boundaries. Configuration may reduce the applicable upper limits but cannot increase them beyond these values (DEC-047).

The maximum theoretical order total under these limits:

```text
999999.99 * 10000 = 9999999900.00    (largest possible item subtotal)
9999999900.00 * 100 = 999999990000.00 (100 distinct items)
```

The maximum theoretical order total is **999999990000.00 TRY**.

### 9.4. Price Snapshotting Example

| Step | Event | Unit price | Quantity | Subtotal |
|---:|---|---|---:|---|
| 1 | Product price is 1250.00 TRY | | | |
| 2 | Three units are added to an order | 1250.00 | 3 | 3750.00 |
| 3 | Item subtotal is calculated | 1250.00 | 3 | 3750.00 |
| 4 | Product price changes to 1500.00 TRY | 1250.00 | 3 | 3750.00 |
| 5 | The existing item's unit price remains 1250.00 | 1250.00 | 3 | 3750.00 |
| 6 | The existing subtotal remains 3750.00 | 1250.00 | 3 | 3750.00 |
| 7 | The quantity changes from three to five | 1250.00 | 5 | |
| 8 | The new subtotal uses the original captured price | 1250.00 | 5 | 6250.00 |

**Why this behaviour is required.** An order must remain a stable record of the price at which each item was added. If later price changes could alter existing items, totals of orders already placed would change without any action on the order. Preserving the price also keeps quantity edits predictable: only the quantity changes, so the subtotal changes only because of the quantity (BR-06, BR-15; DEC-007, DEC-017).

### 9.5. API Representation

- Monetary API values are decimal strings, for example `"1250.00"`.
- Responses contain exactly two decimal places.

Supporting decisions: the domain uses Python `Decimal` (DEC-033), and the database stores integer minor currency units (DEC-032). Conversion details belong in the technical and architecture documents.

## 10. Transactional Consistency

### 10.1. Functional Requirements

| ID | Requirement |
|---|---|
| FR-TRX-001 | Order item creation and total updates must be atomic. |
| FR-TRX-002 | Order item quantity updates and total updates must be atomic. |
| FR-TRX-003 | Order item deletion and total updates must be atomic. |
| FR-TRX-004 | Draft order deletion must include its items in the same transaction. |
| FR-TRX-005 | Failed transactions must not leave partial data. |
| FR-TRX-006 | Order confirmation must preserve domain invariants during concurrent modifications. |

These are business outcomes. They do not prescribe an implementation.

### 10.2. Concurrent Operation Scenario

Request A attempts to confirm a draft order. Request B attempts to add an item to the same order.

| Execution order | Expected outcome |
|---|---|
| Confirmation succeeds first | The later item modification is rejected, because the order is confirmed. |
| Item modification succeeds first | Confirmation may proceed using the updated order state. |
| A temporary database lock prevents an operation from completing | The API may return HTTP 503 according to the approved error contract. |

**Invariant:** no execution order may result in a successful modification of an already confirmed order.

### 10.3. Verification Status

The concurrency mechanism (DEC-034, DEC-061) has **not** been implemented or tested. Its feasibility is subject to the persistence and concurrency testing described in `docs/decisions.md`. This requirement is a Planned verification item with no existing acceptance scenario (see section 16.6).

## 11. System Operations

### 11.1. Functional Requirements

| ID | Requirement |
|---|---|
| FR-SYS-001 | Provide a health-check endpoint. |
| FR-SYS-002 | Provide interactive API documentation. |
| FR-SYS-003 | Provide an OpenAPI specification. |

### 11.2. System Endpoints

| Method | Endpoint | Responsibility |
|---|---|---|
| GET | `/health` | Application liveness |
| GET | `/docs` | Swagger UI |
| GET | `/redoc` | ReDoc |
| GET | `/openapi.json` | OpenAPI specification |

These endpoints are outside the `/api/v1` prefix (DEC-013).

Health-check response:

```json
{
  "status": "healthy"
}
```

- The health endpoint verifies application liveness only.
- Database readiness checks are not part of the approved health-check contract.
- No additional health endpoints are introduced.

## 12. API Standards and Pagination

### 12.1. Common Standards

| Standard | Requirement |
|---|---|
| Business API prefix | `/api/v1` |
| Request format | JSON |
| Business response format | JSON |
| Resource identifiers | Positive integers |
| Field naming | snake_case |
| Timestamp format | ISO 8601 |
| Timezone | UTC |
| Monetary representation | Decimal strings |
| Unknown request fields | Rejected |
| Calculated fields | System-controlled |
| Pagination | Offset-based |
| Default limit | 50 |
| Maximum limit | 100 |
| Default collection ordering | ID ascending |

- DELETE endpoints return HTTP 204 without a response body.
- PUT is a full update of writable resource fields (DEC-023).
- PATCH is not part of the Phase 1 endpoint inventory, and no PATCH endpoint is introduced.
- Contract details that are not approved, such as omitted optional fields, nullable fields and update defaults, are listed as open contract questions in section 17.4.

### 12.2. Pagination

Pagination applies to customer, product and order collections.

```http
GET /api/v1/products?offset=0&limit=20
```

- The response is a JSON array.
- An empty collection returns HTTP 200 with an empty array.
- The intended validation is a non-negative offset and a positive limit that does not exceed the approved maximum.
- Nested OrderItem collections are not paginated, because an order holds at most 100 items.
- Advanced filtering, search and client-controlled sorting are outside Phase 1.
- No pagination metadata and no response envelope are introduced.

## 13. Error Response Contract

### 13.1. HTTP Status Codes

| Status | Meaning |
|---:|---|
| 200 | Successful retrieval or update |
| 201 | Successful creation |
| 204 | Successful deletion |
| 404 | Resource not found |
| 405 | Method not allowed |
| 409 | Business rule or state conflict |
| 422 | Request validation failure |
| 500 | Unexpected server failure |
| 503 | Temporary database availability failure |

### 13.2. Error Response Example

```json
{
  "error": {
    "code": "ORDER_ALREADY_CONFIRMED",
    "message": "A confirmed order cannot be modified.",
    "details": []
  }
}
```

### 13.3. Approved Error Codes

| Error Code | HTTP Status |
|---|---:|
| CUSTOMER_NOT_FOUND | 404 |
| PRODUCT_NOT_FOUND | 404 |
| ORDER_NOT_FOUND | 404 |
| ORDER_ITEM_NOT_FOUND | 404 |
| CUSTOMER_EMAIL_ALREADY_EXISTS | 409 |
| CUSTOMER_HAS_ORDERS | 409 |
| PRODUCT_HAS_ORDER_ITEMS | 409 |
| PRODUCT_INACTIVE | 409 |
| ORDER_ALREADY_CONFIRMED | 409 |
| ORDER_HAS_NO_ITEMS | 409 |
| DUPLICATE_ORDER_ITEM | 409 |
| VALIDATION_ERROR | 422 |
| INTERNAL_SERVER_ERROR | 500 |
| DATABASE_TEMPORARILY_UNAVAILABLE | 503 |

The list does not define an error code for every framework-generated error or business-limit violation. These gaps are open contract questions (section 17.4). No new error codes are introduced here.

### 13.4. Error Handling Rules

- Internal exception details, SQL statements and stack traces are never exposed.
- Required HTTP response headers are preserved. This includes the `Allow` header on HTTP 405 responses.
- Error responses are consistent across business endpoints (DEC-018).

## 14. Business Workflows

The diagrams show validation conditions and business outcomes only. Where several conditions can fail, the diagrams do not define which error is reported first, because no error precedence has been approved.

### 14.1. Order Lifecycle

The lifecycle diagram is in section 7.5.

### 14.2. Order Creation

Conditions: the request contains no unknown or system-controlled fields, and the referenced customer exists.

```mermaid
flowchart TD
    A["Client submits order creation request"] --> B{"All conditions satisfied?"}
    B -->|"No: invalid or system-controlled field"| E1["Reject with 422 VALIDATION_ERROR"]
    B -->|"No: customer does not exist"| E2["Reject with 404 CUSTOMER_NOT_FOUND"]
    B -->|"Yes"| C["Create order with status DRAFT, total 0.00 and no items"]
    C --> D["Commit"]
    D --> F["Respond 201 with the order"]
```

### 14.3. Adding an Order Item

Conditions: the order exists and is DRAFT, the product exists and is active, the quantity is valid, the product is not already in the order, and the 100-item limit is respected.

```mermaid
flowchart TD
    A["Client submits product and quantity"] --> B{"All conditions satisfied?"}
    B -->|"No: order or product not found"| E1["Reject with 404"]
    B -->|"No: order confirmed, product inactive or duplicate product"| E2["Reject with 409"]
    B -->|"No: invalid quantity or system-controlled field"| E3["Reject with 422 VALIDATION_ERROR"]
    B -->|"Yes"| C["Capture the product's current price as the unit price"]
    C --> D["Calculate item subtotal"]
    D --> G["Recalculate order total"]
    G --> H{"Persistence succeeds?"}
    H -->|"Yes"| I["Commit and respond 201 with the item"]
    H -->|"No"| J["Roll back: no item added and total unchanged"]
```

The response for a violation of the item-count limit is an open contract question (section 17.4).

### 14.4. Order Confirmation

Conditions: the order exists, is DRAFT, and contains at least one item.

```mermaid
flowchart TD
    A["Client requests confirmation"] --> B{"All conditions satisfied?"}
    B -->|"No: order not found"| E1["Reject with 404 ORDER_NOT_FOUND"]
    B -->|"No: already confirmed"| E2["Reject with 409 ORDER_ALREADY_CONFIRMED"]
    B -->|"No: order has no items"| E3["Reject with 409 ORDER_HAS_NO_ITEMS"]
    B -->|"Yes"| C["Change status to CONFIRMED"]
    C --> D{"Persistence succeeds?"}
    D -->|"Yes"| F["Commit and respond 200"]
    D -->|"No: temporary lock failure"| G["Roll back and respond 503"]
    D -->|"No: other failure"| H["Roll back and respond 500"]
```

### 14.5. Successful and Failed Transactional Operations

This applies to item creation, quantity update and removal, and to draft order deletion.

```mermaid
flowchart TD
    A["Business operation starts"] --> B["Apply all related changes as one unit of work"]
    B --> C{"Every change succeeded?"}
    C -->|"Yes"| D["Commit all changes together"]
    D --> E["Respond with the success status"]
    C -->|"No: business rule violation"| F["Roll back all changes"]
    C -->|"No: persistence failure"| F
    F --> G["No partial data remains"]
    G --> H["Respond with the matching error: 4xx, 503 or 500"]
```

## 15. Requirements Traceability Matrix

All 39 functional requirements are listed. A requirement without a direct HTTP endpoint references its business operation. The matrix links only relationships that exist in the approved material.

Verification status legend:

- **Planned**: at least one approved acceptance scenario covers the requirement and no gap is known.
- **Planned; additional verification required**: scenarios exist but coverage is partial (see section 16.6).
- **Planned; no existing AC, additional verification required**: no approved scenario covers the requirement.

| Functional Requirement | Business Rules | Related Decisions | API Endpoint | Acceptance Criteria | Verification Status |
|---|---|---|---|---|---|
| FR-CUS-001 | BR-01 | DEC-013, DEC-018, DEC-024, DEC-036, DEC-044 | POST `/api/v1/customers` | AC-CUS-001, AC-CUS-002, AC-CUS-003 | Planned; additional verification required |
| FR-CUS-002 | None | DEC-013, DEC-037 | GET `/api/v1/customers` | AC-CUS-008 | Planned; additional verification required |
| FR-CUS-003 | None | DEC-013, DEC-018, DEC-044 | GET `/api/v1/customers/{customer_id}` | AC-CUS-004 | Planned; additional verification required |
| FR-CUS-004 | BR-01 | DEC-023, DEC-024 | PUT `/api/v1/customers/{customer_id}` | AC-CUS-003, AC-CUS-005, AC-CUS-009 | Planned; additional verification required |
| FR-CUS-005 | BR-10 | DEC-018 | DELETE `/api/v1/customers/{customer_id}` | AC-CUS-006, AC-CUS-007 | Planned |
| FR-PRD-001 | BR-02 | DEC-019, DEC-022, DEC-024, DEC-047 | POST `/api/v1/products` | AC-PRD-001, AC-PRD-002, AC-PRD-003, AC-PRD-010 | Planned; additional verification required |
| FR-PRD-002 | None | DEC-013, DEC-037 | GET `/api/v1/products` | None | Planned; no existing AC, additional verification required |
| FR-PRD-003 | None | DEC-013, DEC-044 | GET `/api/v1/products/{product_id}` | AC-PRD-004 | Planned; additional verification required |
| FR-PRD-004 | BR-02, BR-04, BR-15 | DEC-007, DEC-017, DEC-023, DEC-024 | PUT `/api/v1/products/{product_id}` | AC-PRD-005, AC-PRD-006, AC-PRD-009, AC-PRD-010 | Planned; additional verification required |
| FR-PRD-005 | BR-10 | DEC-018 | DELETE `/api/v1/products/{product_id}` | AC-PRD-007, AC-PRD-008 | Planned |
| FR-ORD-001 | BR-03, BR-13, BR-14 | DEC-013, DEC-024 | POST `/api/v1/orders` | AC-ORD-001, AC-ORD-002, AC-ORD-011 | Planned |
| FR-ORD-002 | None | DEC-013, DEC-037 | GET `/api/v1/orders` | None | Planned; no existing AC, additional verification required |
| FR-ORD-003 | None | DEC-013, DEC-044 | GET `/api/v1/orders/{order_id}` | AC-ORD-003, AC-ORD-013 | Planned |
| FR-ORD-004 | BR-03, BR-09, BR-14 | DEC-008, DEC-023, DEC-024 | PUT `/api/v1/orders/{order_id}` | AC-ORD-004, AC-ORD-005, AC-ORD-011, AC-ORD-014 | Planned |
| FR-ORD-005 | BR-09, BR-11 | DEC-008, DEC-021 | DELETE `/api/v1/orders/{order_id}` | AC-ORD-006, AC-ORD-007, AC-ORD-012 | Planned |
| FR-ORD-006 | BR-09, BR-12, BR-13 | DEC-008, DEC-014, DEC-061 | POST `/api/v1/orders/{order_id}/confirm` | AC-ORD-008, AC-ORD-009, AC-ORD-010 | Planned; additional verification required |
| FR-ORD-007 | BR-08 | DEC-033 | Business operation: total recalculated on item changes and returned in order responses, for example GET `/api/v1/orders/{order_id}` | AC-ORD-013, AC-ITM-016 | Planned; additional verification required |
| FR-ITM-001 | BR-04, BR-05, BR-06, BR-07, BR-08, BR-09, BR-14 | DEC-007, DEC-015, DEC-016, DEC-047 | POST `/api/v1/orders/{order_id}/items` | AC-ITM-001, AC-ITM-002, AC-ITM-003, AC-ITM-004, AC-ITM-005, AC-ITM-006, AC-ITM-007, AC-ITM-008, AC-ITM-014 | Planned; additional verification required |
| FR-ITM-002 | None | DEC-015 | GET `/api/v1/orders/{order_id}/items` | None | Planned; no existing AC, additional verification required |
| FR-ITM-003 | None | DEC-015 | GET `/api/v1/orders/{order_id}/items/{item_id}` | AC-ITM-013 | Planned; additional verification required |
| FR-ITM-004 | BR-05, BR-06, BR-07, BR-08, BR-09, BR-14 | DEC-017, DEC-060, DEC-064 | PUT `/api/v1/orders/{order_id}/items/{item_id}` | AC-ITM-004, AC-ITM-005, AC-ITM-006, AC-ITM-009, AC-ITM-010, AC-ITM-013, AC-ITM-014, AC-ITM-017 | Planned; additional verification required |
| FR-ITM-005 | BR-08, BR-09 | DEC-060 | DELETE `/api/v1/orders/{order_id}/items/{item_id}` | AC-ITM-011, AC-ITM-012, AC-ITM-013, AC-ITM-016 | Planned |
| FR-ITM-006 | BR-06, BR-15 | DEC-007, DEC-017 | Business operation: price captured when adding an item, POST `/api/v1/orders/{order_id}/items` | AC-ITM-001, AC-ITM-015, AC-ITM-017, AC-PRD-009 | Planned; additional verification required |
| FR-ITM-007 | BR-07, BR-08 | DEC-033 | Business operation: recalculation after POST, PUT and DELETE on `/api/v1/orders/{order_id}/items` | AC-ITM-001, AC-ITM-009, AC-ITM-011, AC-ITM-016 | Planned; additional verification required |
| FR-MNY-001 | BR-07, BR-08 | DEC-011, DEC-033 | Business operation: monetary calculation | None | Planned; no existing AC, additional verification required |
| FR-MNY-002 | BR-07, BR-08 | DEC-011, DEC-033 | Business operation: monetary calculation | None | Planned; no existing AC, additional verification required |
| FR-MNY-003 | BR-06, BR-15 | DEC-007, DEC-017 | Business operation: price snapshot preserved | AC-ITM-015, AC-ITM-017, AC-PRD-009 | Planned |
| FR-MNY-004 | BR-08 | DEC-033 | Business operation: total recalculation | AC-ITM-001, AC-ITM-009, AC-ITM-011, AC-ITM-016 | Planned; additional verification required |
| FR-MNY-005 | BR-14 | DEC-022, DEC-024 | POST and PUT on orders and order items | AC-ORD-011, AC-ITM-014 | Planned |
| FR-MNY-006 | None | DEC-019, DEC-047 | Business operation: single currency TRY | None | Planned; no existing AC, additional verification required |
| FR-TRX-001 | BR-11 | DEC-021, DEC-054, DEC-055 | POST `/api/v1/orders/{order_id}/items` | AC-ITM-018 | Planned; additional verification required |
| FR-TRX-002 | BR-11 | DEC-021, DEC-054, DEC-055 | PUT `/api/v1/orders/{order_id}/items/{item_id}` | AC-ITM-018 | Planned; additional verification required |
| FR-TRX-003 | BR-11 | DEC-021, DEC-054, DEC-055 | DELETE `/api/v1/orders/{order_id}/items/{item_id}` | AC-ITM-018 | Planned; additional verification required |
| FR-TRX-004 | BR-11 | DEC-021 | DELETE `/api/v1/orders/{order_id}` | AC-ORD-012 | Planned |
| FR-TRX-005 | BR-11 | DEC-021, DEC-055 | Business operation: rollback on failure | AC-ITM-018 | Planned; additional verification required |
| FR-TRX-006 | BR-09, BR-11, BR-12 | DEC-034, DEC-061 | POST `/api/v1/orders/{order_id}/confirm` and POST `/api/v1/orders/{order_id}/items` | None | Planned; no existing AC, additional verification required |
| FR-SYS-001 | None | DEC-013 | GET `/health` | None | Planned; no existing AC, additional verification required |
| FR-SYS-002 | None | DEC-013 | GET `/docs`, GET `/redoc` | None | Planned; no existing AC, additional verification required |
| FR-SYS-003 | None | DEC-013 | GET `/openapi.json` | None | Planned; no existing AC, additional verification required |

## 16. Functional Acceptance Criteria

### 16.1. Format

Each scenario uses a Given-When-Then description. Fields:

- **Related FR** and **Related BR**: the requirements and rules the scenario exercises. "None" means no business rule applies directly.
- **HTTP**: the status stated by the approved criterion. "Not stated" means the approved criterion defines no status, and none is invented here. For those, the endpoint's success status is in sections 5 to 8.
- **Outcome**: the expected business outcome and, where relevant, the persistence outcome.
- **Verification**: **Planned** for every scenario. No scenario has been executed or passed.

Several scenarios describe a condition that applies to more than one operation. For these, the Given and When text is written generically.

### 16.2. Customer Acceptance Criteria (9 records)

| ID | Related FR | Related BR | Given | When | HTTP | Outcome | Verification |
|---|---|---|---|---|---|---|---|
| AC-CUS-001 | FR-CUS-001 | BR-01 | No customer has the submitted email | A client creates a customer with valid data | 201 | The customer is returned with system-assigned id and timestamps and is persisted. | Planned |
| AC-CUS-002 | FR-CUS-001 | BR-01 | A customer with email E exists | A client creates a customer with email E | 409 | CUSTOMER_EMAIL_ALREADY_EXISTS. No new customer is persisted. | Planned |
| AC-CUS-003 | FR-CUS-001, FR-CUS-004 | None | A customer request is submitted | The email is not in a valid format | 422 | VALIDATION_ERROR. Nothing is created or changed. | Planned |
| AC-CUS-004 | FR-CUS-003 | None | No customer has the requested id | A client retrieves that customer | 404 | CUSTOMER_NOT_FOUND. | Planned |
| AC-CUS-005 | FR-CUS-004 | BR-01 | A customer exists | A client updates it with valid data | 200 | The updated customer is returned and the changes are persisted. | Planned |
| AC-CUS-006 | FR-CUS-005 | BR-10 | A customer exists and has no orders | A client deletes the customer | 204 | The customer no longer exists. | Planned |
| AC-CUS-007 | FR-CUS-005 | BR-10 | A customer exists and has at least one order | A client deletes the customer | 409 | CUSTOMER_HAS_ORDERS. The customer remains. | Planned |
| AC-CUS-008 | FR-CUS-002 | None | No customers exist | A client retrieves the customer collection | 200 | The response is an empty array. | Planned |
| AC-CUS-009 | FR-CUS-004 | BR-01 | Customers A and B exist | A client updates A's email to B's email | 409 | CUSTOMER_EMAIL_ALREADY_EXISTS. Customer A is unchanged. | Planned |

### 16.3. Product Acceptance Criteria (10 records)

| ID | Related FR | Related BR | Given | When | HTTP | Outcome | Verification |
|---|---|---|---|---|---|---|---|
| AC-PRD-001 | FR-PRD-001 | BR-02 | A valid product request | A client creates a product | 201 | The product is returned with system-assigned fields and is persisted. | Planned |
| AC-PRD-002 | FR-PRD-001 | BR-02 | A product request with price 0 | A client creates the product | 422 | VALIDATION_ERROR. No product is persisted. | Planned |
| AC-PRD-003 | FR-PRD-001 | BR-02 | A product request with a negative price | A client creates the product | 422 | VALIDATION_ERROR. No product is persisted. | Planned |
| AC-PRD-004 | FR-PRD-003 | None | No product has the requested id | A client retrieves that product | 404 | PRODUCT_NOT_FOUND. | Planned |
| AC-PRD-005 | FR-PRD-004 | BR-02 | A product exists | A client updates it with valid data | 200 | The updated product is returned and the changes are persisted. | Planned |
| AC-PRD-006 | FR-PRD-004 | BR-04 | An active product exists | A client sets `is_active` to false | 200 | The product is inactive. It can no longer be added as a new order item. | Planned |
| AC-PRD-007 | FR-PRD-005 | BR-10 | A product exists and no order item references it | A client deletes the product | 204 | The product no longer exists. | Planned |
| AC-PRD-008 | FR-PRD-005 | BR-10 | A product is referenced by an order item | A client deletes the product | 409 | PRODUCT_HAS_ORDER_ITEMS. The product remains. | Planned |
| AC-PRD-009 | FR-PRD-004, FR-ITM-006, FR-MNY-003 | BR-06, BR-15 | A product is referenced by existing order items | A client updates the product's price | Not stated | Existing order item prices remain unchanged. | Planned |
| AC-PRD-010 | FR-PRD-001, FR-PRD-004 | None | A product request with a price of more than two decimal places | A client submits the product | 422 | VALIDATION_ERROR. Nothing is created or changed. | Planned |

### 16.4. Order Acceptance Criteria (14 records)

| ID | Related FR | Related BR | Given | When | HTTP | Outcome | Verification |
|---|---|---|---|---|---|---|---|
| AC-ORD-001 | FR-ORD-001 | BR-03, BR-13 | A customer exists | A client creates an order for that customer | 201 | The order is persisted with status DRAFT, total 0.00 and no items. | Planned |
| AC-ORD-002 | FR-ORD-001 | BR-03 | No customer has the submitted id | A client creates an order for it | 404 | CUSTOMER_NOT_FOUND. No order is persisted. | Planned |
| AC-ORD-003 | FR-ORD-003 | None | No order has the requested id | A client retrieves that order | 404 | ORDER_NOT_FOUND. | Planned |
| AC-ORD-004 | FR-ORD-004 | BR-03 | A draft order and another customer exist | A client updates the order with that customer | 200 | The order's customer association is changed and persisted. | Planned |
| AC-ORD-005 | FR-ORD-004 | BR-09 | A confirmed order exists | A client updates the order | 409 | ORDER_ALREADY_CONFIRMED. The order is unchanged. | Planned |
| AC-ORD-006 | FR-ORD-005 | BR-09 | A draft order exists | A client deletes the order | 204 | The order no longer exists. | Planned |
| AC-ORD-007 | FR-ORD-005 | BR-09 | A confirmed order exists | A client deletes the order | 409 | ORDER_ALREADY_CONFIRMED. The order remains. | Planned |
| AC-ORD-008 | FR-ORD-006 | BR-12 | A draft order with at least one item exists | A client confirms the order | 200 | The status becomes CONFIRMED and is persisted. | Planned |
| AC-ORD-009 | FR-ORD-006 | BR-12 | A draft order with no items exists | A client confirms the order | 409 | ORDER_HAS_NO_ITEMS. The order stays DRAFT. | Planned |
| AC-ORD-010 | FR-ORD-006 | BR-09 | A confirmed order exists | A client confirms the order again | 409 | ORDER_ALREADY_CONFIRMED. The order stays CONFIRMED. | Planned |
| AC-ORD-011 | FR-ORD-001, FR-ORD-004, FR-MNY-005 | BR-14 | An order request is submitted | It contains a status or a total amount | 422 | VALIDATION_ERROR. Nothing is created or changed. | Planned |
| AC-ORD-012 | FR-ORD-005, FR-TRX-004 | BR-11 | A draft order with items exists | A client deletes the order | Not stated | The order and all its items are removed together. | Planned |
| AC-ORD-013 | FR-ORD-003, FR-ORD-007 | BR-08 | An order with items exists | A client retrieves the order | Not stated | The order is returned with correct details, its items and the correct total. | Planned |
| AC-ORD-014 | FR-ORD-004 | BR-03 | A draft order exists and no customer has the submitted id | A client updates the order with that customer id | 404 | CUSTOMER_NOT_FOUND. The order is unchanged. | Planned |

### 16.5. OrderItem Acceptance Criteria (18 records)

| ID | Related FR | Related BR | Given | When | HTTP | Outcome | Verification |
|---|---|---|---|---|---|---|---|
| AC-ITM-001 | FR-ITM-001, FR-ITM-006, FR-ITM-007, FR-MNY-004 | BR-04, BR-05, BR-06, BR-07, BR-08 | A draft order and an active product exist | A client adds the product with a valid quantity | 201 | The item is persisted with the captured unit price and calculated subtotal, and the order total is updated. | Planned |
| AC-ITM-002 | FR-ITM-001 | BR-04 | A draft order exists and no product has the submitted id | A client adds that product | 404 | PRODUCT_NOT_FOUND. No item is persisted. | Planned |
| AC-ITM-003 | FR-ITM-001 | BR-04 | A draft order and an inactive product exist | A client adds the product | 409 | PRODUCT_INACTIVE. No item is persisted. | Planned |
| AC-ITM-004 | FR-ITM-001, FR-ITM-004 | BR-05 | An item request is submitted | The quantity is zero | 422 | VALIDATION_ERROR. Nothing is created or changed. | Planned |
| AC-ITM-005 | FR-ITM-001, FR-ITM-004 | BR-05 | An item request is submitted | The quantity is negative | 422 | VALIDATION_ERROR. Nothing is created or changed. | Planned |
| AC-ITM-006 | FR-ITM-001, FR-ITM-004 | BR-05 | An item request is submitted | The quantity is fractional | 422 | VALIDATION_ERROR. Nothing is created or changed. | Planned |
| AC-ITM-007 | FR-ITM-001 | None | A draft order already contains product P | A client adds product P again | 409 | DUPLICATE_ORDER_ITEM. The existing item is unchanged. | Planned |
| AC-ITM-008 | FR-ITM-001 | BR-09 | A confirmed order exists | A client adds an item | 409 | ORDER_ALREADY_CONFIRMED. No item is persisted. | Planned |
| AC-ITM-009 | FR-ITM-004, FR-ITM-007, FR-MNY-004 | BR-05, BR-07, BR-08 | A draft order contains an item | A client updates the item with a valid quantity | 200 | The quantity is updated and persisted. Subtotal and order total follow the calculation rules. | Planned |
| AC-ITM-010 | FR-ITM-004 | BR-09 | A confirmed order contains an item | A client updates the item's quantity | 409 | ORDER_ALREADY_CONFIRMED. The item is unchanged. | Planned |
| AC-ITM-011 | FR-ITM-005, FR-ITM-007, FR-MNY-004 | BR-08 | A draft order contains an item | A client removes the item | 204 | The item is removed and the order total is recalculated. | Planned |
| AC-ITM-012 | FR-ITM-005 | BR-09 | A confirmed order contains an item | A client removes the item | 409 | ORDER_ALREADY_CONFIRMED. The item remains. | Planned |
| AC-ITM-013 | FR-ITM-003, FR-ITM-004, FR-ITM-005 | None | An item belongs to order A, and order B exists | A client accesses the item through order B's path | 404 | ORDER_ITEM_NOT_FOUND. Nothing is changed. | Planned |
| AC-ITM-014 | FR-ITM-001, FR-ITM-004, FR-MNY-005 | BR-14 | An item request is submitted | It contains a unit price or a subtotal | 422 | VALIDATION_ERROR. Nothing is created or changed. | Planned |
| AC-ITM-015 | FR-ITM-006, FR-MNY-003 | BR-06, BR-15 | An order item exists | A product's current price is modified | Not stated | Existing price snapshots remain unchanged. | Planned |
| AC-ITM-016 | FR-ITM-005, FR-ITM-007, FR-MNY-004, FR-ORD-007 | BR-08 | A draft order contains exactly one item | The item is removed | Not stated | The order total becomes 0.00. | Planned |
| AC-ITM-017 | FR-ITM-004, FR-ITM-006, FR-MNY-003 | BR-06, BR-07, BR-15 | An item exists and its product's price has changed | A client updates the item's quantity | Not stated | The original unit price is retained and the subtotal uses it (section 9.4). | Planned |
| AC-ITM-018 | FR-TRX-001, FR-TRX-002, FR-TRX-003, FR-TRX-005 | BR-11 | An item operation is in progress | Persistence fails | Not stated | All related changes are rolled back and no partial data remains. | Planned |

Existing criteria are not renumbered, removed or merged. Criteria that concern domain or persistence behaviour have no invented HTTP status.

### 16.6. Additional Testing Considerations

The 51 scenarios are a baseline. The following areas need verification beyond them. These are **planned testing considerations**. They are not new numbered acceptance criteria.

| Area | Related requirements | Gap |
|---|---|---|
| Health and documentation endpoints | FR-SYS-001, FR-SYS-002, FR-SYS-003 | No scenario covers them. |
| Pagination boundaries | FR-CUS-002, FR-PRD-002, FR-ORD-002 | Limits of 0, 1, 100 and 101, and negative offsets. |
| Default collection ordering | FR-CUS-002, FR-PRD-002, FR-ORD-002 | ID ascending is not covered. |
| Case-insensitive email uniqueness | FR-CUS-001, FR-CUS-004 | AC-CUS-002 and AC-CUS-009 do not state letter-case variation. |
| Maximum product price | FR-PRD-001, FR-PRD-004 | Boundary values 0.01 and 999999.99, and values just outside them. |
| Maximum item quantity | FR-ITM-001, FR-ITM-004 | Boundary at 10000 and above it. |
| Maximum number of distinct items | FR-ITM-001 | The 100-item limit and the response to exceeding it. |
| Empty and invalid resource identifiers | All resource endpoints | Non-numeric, zero and negative identifiers. |
| Missing parent orders | FR-ITM-001 to FR-ITM-005 | Item operations on an order that does not exist. |
| Unknown request fields | All write endpoints | Only status, totals, unit price and subtotal are covered. |
| PUT semantics | FR-CUS-004, FR-PRD-004, FR-ORD-004, FR-ITM-004 | Full-update behaviour and omitted fields. |
| HTTP 405 response headers | All endpoints | The `Allow` header. |
| Database lock timeout behaviour | FR-TRX-006 | The 503 response. |
| Concurrent confirmation and item modification | FR-TRX-006 | The scenario in section 10.2. |
| Transaction rollback during different order operations | FR-TRX-001 to FR-TRX-005 | AC-ITM-018 is generic. Order deletion and confirmation are not covered. |

## 17. Phase Boundaries and Limitations

### 17.1. Phase 1 Scope

- Customer CRUD
- Product CRUD
- Order CRUD
- OrderItem management
- Order confirmation
- Price snapshotting
- Monetary calculations
- Basic pagination
- Business validation
- Transactional consistency
- System and documentation endpoints

### 17.2. Phase 2 Scope

These are **future** capabilities. None is part of Phase 1.

- Discount strategies
- Strategy Pattern implementation
- Order cancellation
- Refund eligibility
- Inventory management
- Advanced filtering
- Claude Code-specific training capabilities

### 17.3. Limitations

- Authentication and authorization are outside Phase 1.
- The baseline API must not be presented as a production-ready public service.
- Only one currency, TRY, is supported.
- No requirement in this document has been implemented or verified.

### 17.4. Open Contract Questions

These details are not covered by the approved material. They are recorded as questions and have not been decided.

| # | Question |
|---|---|
| Q1 | Which status and error code apply when a business limit is exceeded: price above 999999.99, quantity above 10000, or more than 100 distinct items? |
| Q2 | Which error code is used for HTTP 405 responses? The approved list has none, although the `Allow` header is required. |
| Q3 | Which error code and status apply to an unknown route, and to a malformed, zero or negative resource identifier? |
| Q4 | What is the structure of entries in the `details` array of an error response? |
| Q5 | How are omitted optional fields treated in a PUT request, for example an omitted `description`? Is `description` nullable? |
| Q6 | Is `is_active` required in a PUT request, or does its default of `true` apply only on creation? |
| Q7 | What does the response body of `POST /api/v1/orders/{order_id}/confirm` contain? Only the success status 200 is approved. |
| Q8 | How are invalid pagination values handled: rejected with a validation error, or adjusted? Does this include `limit=0` and a limit above 100? |
| Q9 | Do order collection responses include each order's `items`? |
| Q10 | Which operations change `updated_at`, for example does an item change update the parent order's timestamp? |
| Q11 | Is the case of a stored email preserved in responses, given that uniqueness is case-insensitive? Is there a maximum email length? Is a product name trimmed like customer names? |
| Q12 | Which status and error code apply when a persistence failure other than a recognized temporary lock failure occurs during an item operation (AC-ITM-018)? |
| Q13 | Which error is reported first when several conditions fail at once? No precedence is approved. |

## 18. Requirements Change Management

Requirements change only through this process:

1. Identify the affected requirement.
2. Explain the reason for the proposed change.
3. Identify the affected business rules.
4. Identify the affected API contracts.
5. Identify the affected engineering decisions.
6. Identify the affected acceptance criteria and tests.
7. Obtain explicit approval.
8. Update the relevant documents.
9. Validate consistency.

Rules:

- Existing requirement identifiers must remain traceable.
- Requirements are never silently deleted or renumbered.
- A change that conflicts with an approved decision follows the decision change procedure in `docs/decisions.md`.
- Resolving an open contract question (section 17.4) is a requirements change and follows this process.
