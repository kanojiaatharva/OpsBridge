"""Validate key relationships and expected arithmetic in the synthetic OpsBridge dataset."""
from __future__ import annotations

import csv
import json
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "sample"


def rows(filename: str) -> list[dict[str, str]]:
    with (DATA / filename).open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def main() -> None:
    suppliers = {r["supplier_id"] for r in rows("suppliers.csv")}
    products = {r["sku"] for r in rows("products.csv")}
    pos = {r["po_id"] for r in rows("purchase_orders.csv")}
    orders = {r["order_id"] for r in rows("sales_orders.csv")}
    invoices = {r["invoice_id"] for r in rows("invoices.csv")}

    inventory = rows("inventory.csv")
    po_items = rows("purchase_order_items.csv")
    order_items = rows("order_items.csv")
    invoice_items = rows("invoice_items.csv")

    errors: list[str] = []
    for row in rows("purchase_orders.csv"):
        if row["supplier_id"] not in suppliers:
            errors.append(f"Unknown supplier in PO {row['po_id']}")
    for row in inventory + po_items + order_items + invoice_items:
        if row["sku"] not in products:
            errors.append(f"Unknown SKU: {row['sku']}")
    for row in po_items:
        if row["po_id"] not in pos:
            errors.append(f"Unknown PO in PO item: {row['po_id']}")
    for row in order_items:
        if row["order_id"] not in orders:
            errors.append(f"Unknown order in order item: {row['order_id']}")
    for row in invoice_items:
        if row["invoice_id"] not in invoices:
            errors.append(f"Unknown invoice in invoice item: {row['invoice_id']}")

    available = sum(int(r["available_qty"]) for r in inventory if r["sku"] == "DOCK-204")
    statuses = {r["order_id"]: r["status"] for r in rows("sales_orders.csv")}
    demand = sum(
        int(r["quantity"])
        for r in order_items
        if r["sku"] == "DOCK-204" and statuses.get(r["order_id"]) in {"open", "confirmed", "processing"}
    )
    shortage = max(0, demand - available)

    po_price = next(Decimal(r["unit_price"]) for r in po_items if r["po_id"] == "PO-1042" and r["sku"] == "DOCK-204")
    inv_price = next(Decimal(r["unit_price"]) for r in invoice_items if r["invoice_id"] == "INV-882" and r["sku"] == "DOCK-204")
    inv_qty = next(int(r["quantity"]) for r in invoice_items if r["invoice_id"] == "INV-882" and r["sku"] == "DOCK-204")
    variance = (inv_price - po_price) * inv_qty

    email_data = json.loads((DATA / "supplier_emails.json").read_text(encoding="utf-8"))
    if not any(m.get("related_po_id") == "PO-1042" for m in email_data):
        errors.append("Missing supplier email for PO-1042")

    if errors:
        print("DATA VALIDATION FAILED")
        for error in errors:
            print(f" - {error}")
        raise SystemExit(1)

    print("DATA VALIDATION PASSED")
    print(f"DOCK-204 available: {available}")
    print(f"DOCK-204 open demand (cancelled excluded): {demand}")
    print(f"DOCK-204 snapshot shortage: {shortage}")
    print(f"INV-882 pre-tax unit-price variance: INR {inv_price - po_price}")
    print(f"INV-882 pre-tax total variance: INR {variance}")

    assert shortage == 24, f"Expected shortage 24, got {shortage}"
    assert variance == Decimal("6000.00"), f"Expected variance 6000.00, got {variance}"


if __name__ == "__main__":
    main()
