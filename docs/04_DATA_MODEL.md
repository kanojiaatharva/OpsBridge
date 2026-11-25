# Data Model — OpsBridge

## Canonical entities

| Entity | Purpose | Natural / external key |
|---|---|---|
| Supplier | Supplier and contact metadata | `supplier_id` |
| Product | SKU catalogue | `sku` |
| Inventory | Current available stock by SKU/warehouse | `inventory_id` or (`sku`, `warehouse_id`) |
| SalesOrder | Customer order header | `order_id` |
| OrderItem | SKU quantities committed by an order | (`order_id`, `line_number`) |
| PurchaseOrder | Approved supplier order | `po_id` |
| Invoice | Supplier invoice header | `invoice_id` |
| InvoiceItem | Invoiced SKU/quantity/unit price | (`invoice_id`, `line_number`) |
| SupplierMessage | Supplier email/message | `message_id` |
| Exception | A detected operational issue | `exception_id` |
| Evidence | Source record or calculation supporting a finding | `evidence_id` |
| Investigation | User/agent investigation run | `investigation_id` |
| ActionProposal | Proposed business action | `action_id` |
| AuditLog | Append-only action/security event | `audit_id` |

## Key relationships

```mermaid
erDiagram
  SUPPLIER ||--o{ PURCHASE_ORDER : receives
  SUPPLIER ||--o{ INVOICE : issues
  SUPPLIER ||--o{ SUPPLIER_MESSAGE : sends
  PRODUCT ||--o{ INVENTORY : stocked_as
  PRODUCT ||--o{ ORDER_ITEM : ordered_as
  PRODUCT ||--o{ INVOICE_ITEM : billed_as
  SALES_ORDER ||--|{ ORDER_ITEM : contains
  PURCHASE_ORDER ||--o{ INVOICE : referenced_by
  PURCHASE_ORDER ||--|{ PURCHASE_ORDER_ITEM : contains
  EXCEPTION ||--o{ EVIDENCE : supported_by
  INVESTIGATION ||--o{ EVIDENCE : retrieves
  INVESTIGATION ||--o{ ACTION_PROPOSAL : proposes
  ACTION_PROPOSAL ||--o{ AUDIT_LOG : records
```

> The SQL starter includes the core tables. Add `purchase_order_items` and dedicated investigation/action tables as you implement the full schema; do not overload a single JSON blob with all business state.

## Data and calculation definitions

- **Available quantity:** stock currently usable for new allocation, not total on-hand if reserved/blocked stock exists.
- **Open demand:** sum of order-item quantities for orders in configured open statuses and within the relevant planning horizon.
- **Shortage quantity:** `max(0, open_demand - available_quantity)`.
- **Invoice unit-price variance:** `invoice_unit_price - po_unit_price` for matched SKU and currency, before tax/freight unless the schema explicitly separates those components.
- **Invoice variance total:** unit-price variance × matched quantity. Show the inputs and state assumptions.
- **Supplier delay:** revised ETA later than the purchase order's required/committed date. Distinguish a PO's expected arrival date from a customer order's required-by date.
- **Order at risk:** a business rule that links a customer order's required date and item demand to available inventory and expected inbound supply. For the MVP, flag risk when current stock is insufficient and inbound supply is expected after the relevant customer requirement date. State this as a risk, not a guaranteed late delivery.

## Data quality rules

- All IDs are unique within their entity.
- Foreign-key references must resolve.
- Quantities must be non-negative integers unless fractional units are explicitly supported.
- Monetary amounts use decimal arithmetic, never binary floating-point arithmetic.
- Currency must be stored explicitly (INR in the seed scenario).
- Store timestamps in UTC; display in `Asia/Kolkata` for the demo.
- Preserve source filename/message ID and ingestion timestamp for imported documents/messages.

## Seed scenario expected calculations

- Available `DOCK-204`: 18 units.
- Open order demand for `DOCK-204`: 20 + 22 = 42 units.
- Snapshot shortage: 42 − 18 = **24 units**.
- PO unit price: ₹1,200; invoice unit price: ₹1,250.
- Unit-price variance: ₹50.
- For 120 matched units, pre-tax variance: 120 × ₹50 = **₹6,000**.

These figures are valid only for the synthetic sample snapshot. Real allocation risk needs warehouse, reservation, order priority and receipt timing rules.
