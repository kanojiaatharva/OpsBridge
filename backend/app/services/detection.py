import re
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    Evidence,
    ExceptionRecord,
    Inventory,
    Invoice,
    InvoiceItem,
    OrderItem,
    PurchaseOrder,
    PurchaseOrderItem,
    SalesOrder,
    SupplierMessage,
)
from app.utils import utc_iso

OPEN_ORDER_STATUSES = {"open", "confirmed", "processing"}
RULE_IDS = {
    "STOCK_SHORTAGE": "stock_shortage.v1",
    "SUPPLIER_DELAY": "supplier_delay.v1",
    "INVOICE_MISMATCH": "invoice_mismatch.v1",
}


def _message_eta(message: SupplierMessage) -> date | None:
    for match in re.finditer(
        r"\b(\d{1,2}\s+[A-Za-z]+\s+\d{4}|\d{4}-\d{2}-\d{2})\b", message.body
    ):
        value = match.group(1)
        try:
            return date.fromisoformat(value) if "-" in value else datetime.strptime(value, "%d %B %Y").date()
        except ValueError:
            continue
    return None


def _evidence(
    db: Session,
    exception_id: str,
    evidence_id: str,
    source_type: str,
    source_id: str,
    excerpt: str,
    metadata: dict | None = None,
) -> None:
    db.add(
        Evidence(
            evidence_id=evidence_id,
            exception_id=exception_id,
            source_type=source_type,
            source_id=source_id,
            excerpt=excerpt,
            metadata_json=metadata or {},
        )
    )


def rebuild_exceptions(db: Session) -> None:
    db.query(Evidence).delete()
    db.query(ExceptionRecord).delete()
    db.flush()

    products = set(db.scalars(select(Inventory.sku).distinct()).all())
    for sku in products:
        inventory_rows = db.scalars(select(Inventory).where(Inventory.sku == sku)).all()
        available = sum(row.available_qty for row in inventory_rows)
        demand_rows = db.execute(
            select(OrderItem, SalesOrder)
            .join(SalesOrder, SalesOrder.order_id == OrderItem.order_id)
            .where(OrderItem.sku == sku)
        ).all()
        open_rows = [(item, order) for item, order in demand_rows if order.status.lower() in OPEN_ORDER_STATUSES]
        demand = sum(item.quantity for item, _ in open_rows)
        shortage = max(0, demand - available)
        if shortage <= 0:
            continue
        exception_id = f"EXC-STOCK-{sku}"
        order_ids = sorted({order.order_id for _, order in open_rows})
        refs = [sku, *[row.inventory_id for row in inventory_rows], *order_ids]
        calculation = {
            "sku": sku,
            "available": available,
            "open_demand": demand,
            "shortage": shortage,
            "included_orders": [{"order_id": order.order_id, "quantity": item.quantity} for item, order in open_rows],
            "excluded_statuses": ["cancelled", "closed"],
        }
        db.add(
            ExceptionRecord(
                exception_id=exception_id,
                exception_type="STOCK_SHORTAGE",
                severity="high",
                status="open",
                summary=f"Open demand exceeds available inventory by {shortage} units.",
                rule_id=RULE_IDS["STOCK_SHORTAGE"],
                entity_refs=refs,
                calculation=calculation,
            )
        )
        db.flush()
        for inventory_row in inventory_rows:
            _evidence(
                db, exception_id, f"EV-{sku}-INV-{inventory_row.inventory_id}", "inventory",
                inventory_row.inventory_id,
                f"{inventory_row.available_qty} units available at {inventory_row.warehouse_id}.",
                {"available_qty": inventory_row.available_qty, "warehouse_id": inventory_row.warehouse_id},
            )
        for item, order in open_rows:
            _evidence(
                db, exception_id, f"EV-{sku}-{order.order_id}-{item.line_number}", "sales_order",
                f"{order.order_id}:{item.line_number}", f"{item.quantity} units required by {order.required_by.isoformat()}.",
                {"quantity": item.quantity, "required_by": order.required_by.isoformat()},
            )

    for po in db.scalars(select(PurchaseOrder)).all():
        messages = db.scalars(
            select(SupplierMessage)
            .where(SupplierMessage.related_po_id == po.po_id)
            .order_by(SupplierMessage.received_at.desc())
        ).all()
        msg_eta = next((_message_eta(msg) for msg in messages if _message_eta(msg)), None)
        revised = msg_eta or po.revised_eta
        if revised is None or revised <= po.promised_arrival:
            continue
        message = next((msg for msg in messages if _message_eta(msg) == revised), None)
        exception_id = f"EXC-DELAY-{po.po_id}"
        refs = [po.po_id]
        if message:
            refs.append(message.message_id)
        calculation = {
            "po_id": po.po_id,
            "promised_arrival": po.promised_arrival.isoformat(),
            "revised_eta": revised.isoformat(),
            "delay_days": (revised - po.promised_arrival).days,
            "date_source": f"supplier_message:{message.message_id}" if message else "purchase_order.revised_eta",
        }
        db.add(
            ExceptionRecord(
                exception_id=exception_id,
                exception_type="SUPPLIER_DELAY",
                severity="high",
                status="open",
                summary=f"{po.po_id} is expected {calculation['delay_days']} days later than its promised arrival.",
                rule_id=RULE_IDS["SUPPLIER_DELAY"],
                entity_refs=refs,
                calculation=calculation,
            )
        )
        db.flush()
        _evidence(
            db, exception_id, f"EV-{po.po_id}-PO", "purchase_order", po.po_id,
            f"Promised arrival {po.promised_arrival.isoformat()}; revised ETA {revised.isoformat()}.",
            calculation,
        )
        if message:
            _evidence(db, exception_id, f"EV-{po.po_id}-MSG", "supplier_message", message.message_id,
                      message.body, {"received_at": utc_iso(message.received_at)})

    for invoice in db.scalars(select(Invoice).where(Invoice.po_id.is_not(None))).all():
        po = db.get(PurchaseOrder, invoice.po_id)
        if po is None or po.currency != invoice.currency:
            continue
        po_lines = db.scalars(select(PurchaseOrderItem).where(PurchaseOrderItem.po_id == po.po_id)).all()
        invoice_lines = db.scalars(
            select(InvoiceItem).where(InvoiceItem.invoice_id == invoice.invoice_id)
        ).all()
        for invoice_line in invoice_lines:
            po_line = next((line for line in po_lines if line.sku == invoice_line.sku), None)
            if po_line is None:
                continue
            price_delta = Decimal(invoice_line.unit_price) - Decimal(po_line.unit_price)
            quantity_delta = invoice_line.quantity - po_line.quantity
            if price_delta == 0 and quantity_delta == 0:
                continue
            exception_id = f"EXC-INVOICE-{invoice.invoice_id}-{invoice_line.sku}"
            total_variance = price_delta * min(invoice_line.quantity, po_line.quantity)
            calculation = {
                "invoice_id": invoice.invoice_id,
                "po_id": po.po_id,
                "sku": invoice_line.sku,
                "currency": invoice.currency,
                "invoice_quantity": invoice_line.quantity,
                "po_quantity": po_line.quantity,
                "quantity_variance": quantity_delta,
                "invoice_unit_price": str(invoice_line.unit_price),
                "po_unit_price": str(po_line.unit_price),
                "unit_price_variance": str(price_delta),
                "matched_quantity": min(invoice_line.quantity, po_line.quantity),
                "pre_tax_price_variance": str(total_variance),
                "tax_and_freight_included": False,
            }
            db.add(
                ExceptionRecord(
                    exception_id=exception_id,
                    exception_type="INVOICE_MISMATCH",
                    severity="medium",
                    status="open",
                    summary=f"{invoice.invoice_id} differs from {po.po_id} for {invoice_line.sku}: "
                    f"{invoice.currency} {price_delta} per unit.",
                    rule_id=RULE_IDS["INVOICE_MISMATCH"],
                    entity_refs=[invoice.invoice_id, po.po_id, invoice_line.sku],
                    calculation=calculation,
                )
            )
            db.flush()
            _evidence(db, exception_id, f"EV-{invoice.invoice_id}-INV-{invoice_line.line_number}", "invoice_item",
                      f"{invoice.invoice_id}:{invoice_line.line_number}",
                      f"Invoice unit price {invoice_line.unit_price}; quantity {invoice_line.quantity}.", calculation)
            _evidence(db, exception_id, f"EV-{invoice.invoice_id}-PO-{po_line.line_number}", "purchase_order_item",
                      f"{po.po_id}:{po_line.line_number}",
                      f"PO unit price {po_line.unit_price}; quantity {po_line.quantity}.", calculation)
    db.flush()
