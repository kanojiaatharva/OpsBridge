# Synthetic sample data

All records in this directory are fictional and generated for the OpsBridge showcase. They must not be represented as real company data.

## Files

- `suppliers.csv`, `products.csv`, `inventory.csv`
- `purchase_orders.csv`, `purchase_order_items.csv`
- `sales_orders.csv`, `order_items.csv`
- `invoices.csv`, `invoice_items.csv`
- `supplier_emails.json`
- `INV-882.txt` (human-readable invoice source sample)

## Intended seeded findings

1. `DOCK-204` open demand is 20 + 22 = 42 units. The cancelled order `SO-5003` (10 units) must be excluded. Inventory is 18 units, so current snapshot shortage is 24 units.
2. `PO-1042` was promised for 26 November 2026 and the supplier message revises ETA to 29 November 2026.
3. `INV-882` has 120 units at ₹1,250; `PO-1042` has 120 units at ₹1,200. Price variance is ₹50/unit or ₹6,000 before tax/freight, if the line quantities are matched.

## Important modelling note

The seed data demonstrates a risk scenario, not a fully allocated fulfilment plan. The MVP should say the orders **may be at risk**; it must not claim a specific customer order is certainly late without modelling allocation, reservations, warehouse constraints and inbound receipt timing.
