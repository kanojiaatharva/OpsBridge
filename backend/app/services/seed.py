import csv
import json
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.models import (
    Evidence,
    ExceptionRecord,
    Inventory,
    Invoice,
    InvoiceItem,
    OrderItem,
    Product,
    PurchaseOrder,
    PurchaseOrderItem,
    SalesOrder,
    Supplier,
    SupplierMessage,
)
from app.services.detection import rebuild_exceptions

SAMPLE_DIR = Path(__file__).resolve().parents[3] / "data" / "sample"
CSV_FILES = (
    "suppliers.csv",
    "products.csv",
    "inventory.csv",
    "purchase_orders.csv",
    "purchase_order_items.csv",
    "sales_orders.csv",
    "order_items.csv",
    "invoices.csv",
    "invoice_items.csv",
)


class SeedValidationError(ValueError):
    pass


def _read_csv(filename: str) -> list[dict[str, str]]:
    try:
        with (SAMPLE_DIR / filename).open(newline="", encoding="utf-8-sig") as source:
            return list(csv.DictReader(source))
    except OSError as exc:
        raise SeedValidationError(f"Unable to read sample file {filename}: {exc}") from exc


def _read_sources() -> dict[str, list[dict]]:
    data: dict[str, list[dict]] = {name: _read_csv(name) for name in CSV_FILES}
    try:
        messages = json.loads((SAMPLE_DIR / "supplier_emails.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SeedValidationError(f"Unable to read supplier_emails.json: {exc}") from exc
    if not isinstance(messages, list):
        raise SeedValidationError("supplier_emails.json must contain a list.")
    data["supplier_emails.json"] = messages
    return data


def _validate(data: dict[str, list[dict]]) -> None:
    errors: list[str] = []
    required = {
        "suppliers.csv": ("supplier_id", "name", "status"),
        "products.csv": ("sku", "name", "currency"),
        "inventory.csv": ("inventory_id", "sku", "warehouse_id", "available_qty", "updated_at"),
        "purchase_orders.csv": ("po_id", "supplier_id", "status", "promised_arrival", "currency"),
        "purchase_order_items.csv": ("po_id", "line_number", "sku", "quantity", "unit_price"),
        "sales_orders.csv": ("order_id", "customer_ref", "status", "required_by"),
        "order_items.csv": ("order_id", "line_number", "sku", "quantity"),
        "invoices.csv": ("invoice_id", "supplier_id", "invoice_date", "currency"),
        "invoice_items.csv": ("invoice_id", "line_number", "sku", "quantity", "unit_price"),
        "supplier_emails.json": ("message_id", "supplier_id", "received_at", "subject", "body"),
    }
    for filename, columns in required.items():
        for row_number, row in enumerate(data[filename], start=1):
            if not isinstance(row, dict):
                errors.append(f"{filename} row {row_number} must be an object.")
                continue
            missing = [
                column for column in columns
                if row.get(column) is None or not str(row.get(column, "")).strip()
            ]
            if missing:
                errors.append(f"{filename} row {row_number} is missing: {', '.join(missing)}.")
    if any(not isinstance(row, dict) for rows in data.values() for row in rows):
        raise SeedValidationError("; ".join(errors))
    keyed = {
        "suppliers.csv": "supplier_id",
        "products.csv": "sku",
        "inventory.csv": "inventory_id",
        "purchase_orders.csv": "po_id",
        "sales_orders.csv": "order_id",
        "invoices.csv": "invoice_id",
        "supplier_emails.json": "message_id",
    }
    identifiers: dict[str, set[str]] = {}
    for filename, key in keyed.items():
        ids = [str(row.get(key, "")).strip() for row in data[filename]]
        if any(not value for value in ids):
            errors.append(f"{filename} contains a missing {key}.")
        if len(set(ids)) != len(ids):
            errors.append(f"{filename} contains duplicate {key} values.")
        identifiers[filename] = set(ids)

    def require(filename: str, column: str, target: str) -> None:
        for row in data[filename]:
            if row.get(column) and row[column] not in identifiers[target]:
                errors.append(f"{filename} references unknown {column} {row[column]!r}.")

    require("inventory.csv", "sku", "products.csv")
    require("purchase_orders.csv", "supplier_id", "suppliers.csv")
    require("purchase_order_items.csv", "po_id", "purchase_orders.csv")
    require("purchase_order_items.csv", "sku", "products.csv")
    require("order_items.csv", "order_id", "sales_orders.csv")
    require("order_items.csv", "sku", "products.csv")
    require("invoices.csv", "supplier_id", "suppliers.csv")
    require("invoices.csv", "po_id", "purchase_orders.csv")
    require("invoice_items.csv", "invoice_id", "invoices.csv")
    require("invoice_items.csv", "sku", "products.csv")
    require("supplier_emails.json", "supplier_id", "suppliers.csv")
    require("supplier_emails.json", "related_po_id", "purchase_orders.csv")

    for filename in ("purchase_order_items.csv", "invoice_items.csv", "order_items.csv"):
        seen: set[tuple[str, str]] = set()
        parent_key = "po_id" if filename == "purchase_order_items.csv" else (
            "invoice_id" if filename == "invoice_items.csv" else "order_id"
        )
        for row in data[filename]:
            key = (row.get(parent_key, ""), row.get("line_number", ""))
            if key in seen:
                errors.append(f"{filename} contains duplicate line {key}.")
            seen.add(key)
            try:
                if int(row["line_number"]) < 1:
                    errors.append(f"{filename} line number must be positive in {key}.")
            except (KeyError, TypeError, ValueError):
                errors.append(f"{filename} has invalid line number in {key}.")
            try:
                quantity = int(row["quantity"])
                if quantity < 0:
                    errors.append(f"{filename} has negative quantity in {key}.")
            except (KeyError, TypeError, ValueError):
                errors.append(f"{filename} has invalid quantity in {key}.")
            if "unit_price" in row:
                try:
                    price = Decimal(row["unit_price"])
                    if not price.is_finite() or price < 0:
                        errors.append(f"{filename} has negative unit price in {key}.")
                except (InvalidOperation, TypeError, ValueError):
                    errors.append(f"{filename} has invalid unit price in {key}.")
    for filename in ("inventory.csv",):
        for row in data[filename]:
            try:
                if int(row["available_qty"]) < 0:
                    errors.append(f"{filename} has negative available quantity.")
            except (KeyError, TypeError, ValueError):
                errors.append(f"{filename} has invalid available quantity.")
            try:
                timestamp = datetime.fromisoformat(row["updated_at"].replace("Z", "+00:00"))
                if timestamp.tzinfo is None:
                    errors.append(f"{filename} updated_at must include a timezone.")
            except (AttributeError, KeyError, TypeError, ValueError):
                errors.append(f"{filename} has invalid updated_at.")
    for filename, column in (
        ("purchase_orders.csv", "promised_arrival"),
        ("purchase_orders.csv", "revised_eta"),
        ("sales_orders.csv", "required_by"),
        ("invoices.csv", "invoice_date"),
    ):
        for row in data[filename]:
            if not row.get(column):
                continue
            try:
                date.fromisoformat(row[column])
            except (TypeError, ValueError):
                errors.append(f"{filename} has invalid {column}: {row[column]!r}.")
    for filename, column in (("supplier_emails.json", "received_at"),):
        for row in data[filename]:
            try:
                timestamp = datetime.fromisoformat(row[column].replace("Z", "+00:00"))
                if timestamp.tzinfo is None:
                    errors.append(f"{filename} {column} must include a timezone.")
            except (KeyError, ValueError, AttributeError):
                errors.append(f"{filename} has invalid {column}.")
    for filename in ("products.csv", "purchase_orders.csv", "invoices.csv"):
        for row in data[filename]:
            currency = str(row.get("currency", ""))
            if len(currency) != 3:
                errors.append(f"{filename} has invalid currency {currency!r}; expected a 3-letter code.")
    if errors:
        raise SeedValidationError("; ".join(errors))


def _date(value: str) -> date:
    return date.fromisoformat(value)


def _datetime(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError(f"Timestamp must include a timezone: {value}")
    return parsed.astimezone(timezone.utc)


def import_sample_data(db: Session) -> dict:
    data = _read_sources()
    _validate(data)
    try:
        for model in (
            Evidence, ExceptionRecord, SupplierMessage, InvoiceItem, Invoice,
            PurchaseOrderItem, OrderItem, Inventory, SalesOrder, PurchaseOrder,
            Product, Supplier,
        ):
            db.execute(delete(model))
        db.flush()
        db.add_all(Supplier(**row) for row in data["suppliers.csv"])
        db.flush()
        db.add_all(Product(**row) for row in data["products.csv"])
        db.flush()
        db.add_all(
            Inventory(
                inventory_id=row["inventory_id"], sku=row["sku"], warehouse_id=row["warehouse_id"],
                available_qty=int(row["available_qty"]), updated_at=_datetime(row["updated_at"]),
            ) for row in data["inventory.csv"]
        )
        db.flush()
        db.add_all(
            PurchaseOrder(
                po_id=row["po_id"], supplier_id=row["supplier_id"], status=row["status"],
                promised_arrival=_date(row["promised_arrival"]),
                revised_eta=_date(row["revised_eta"]) if row.get("revised_eta") else None,
                currency=row.get("currency", "INR"),
            ) for row in data["purchase_orders.csv"]
        )
        db.flush()
        db.add_all(
            PurchaseOrderItem(
                po_id=row["po_id"], line_number=int(row["line_number"]), sku=row["sku"],
                quantity=int(row["quantity"]), unit_price=Decimal(row["unit_price"]),
            ) for row in data["purchase_order_items.csv"]
        )
        db.flush()
        db.add_all(
            SalesOrder(
                order_id=row["order_id"], customer_ref=row["customer_ref"], status=row["status"],
                required_by=_date(row["required_by"]),
            ) for row in data["sales_orders.csv"]
        )
        db.flush()
        db.add_all(
            OrderItem(
                order_id=row["order_id"], line_number=int(row["line_number"]),
                sku=row["sku"], quantity=int(row["quantity"]),
            ) for row in data["order_items.csv"]
        )
        db.flush()
        db.add_all(
            Invoice(
                invoice_id=row["invoice_id"], supplier_id=row["supplier_id"], po_id=row.get("po_id") or None,
                invoice_date=_date(row["invoice_date"]), currency=row.get("currency", "INR"),
                source_file=row.get("source_file"),
            ) for row in data["invoices.csv"]
        )
        db.flush()
        db.add_all(
            InvoiceItem(
                invoice_id=row["invoice_id"], line_number=int(row["line_number"]), sku=row["sku"],
                quantity=int(row["quantity"]), unit_price=Decimal(row["unit_price"]),
            ) for row in data["invoice_items.csv"]
        )
        db.flush()
        db.add_all(
            SupplierMessage(
                message_id=row["message_id"], supplier_id=row["supplier_id"],
                related_po_id=row.get("related_po_id"), received_at=_datetime(row["received_at"]),
                sender=row.get("from"), subject=row["subject"], body=row["body"],
            ) for row in data["supplier_emails.json"]
        )
        db.flush()
        rebuild_exceptions(db)
        db.commit()
    except Exception:
        db.rollback()
        raise
    return {
        "status": "imported",
        "idempotent": True,
        "records": {filename: len(rows) for filename, rows in data.items()},
        "exceptions_created": db.query(ExceptionRecord).count(),
    }
