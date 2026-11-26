import logging

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.auth import Principal, current_principal, require_operator
from app.database import get_db
from app.models import (
    AuditLog,
    Evidence,
    ExceptionRecord,
    OrderItem,
    PurchaseOrder,
    PurchaseOrderItem,
    SalesOrder,
    Supplier,
)
from app.services.seed import SeedValidationError, import_sample_data
from app.utils import utc_iso

router = APIRouter()
logger = logging.getLogger(__name__)


def _exception_json(db: Session, item: ExceptionRecord) -> dict:
    evidence = db.scalars(
        select(Evidence).where(Evidence.exception_id == item.exception_id).order_by(Evidence.evidence_id)
    ).all()
    return {
        "exception_id": item.exception_id,
        "type": item.exception_type,
        "severity": item.severity,
        "status": item.status,
        "rule_id": item.rule_id,
        "entity_refs": item.entity_refs,
        "summary": item.summary,
        "calculation": item.calculation,
        "evidence_ids": [e.evidence_id for e in evidence],
        "evidence": [
            {
                "evidence_id": e.evidence_id,
                "source_type": e.source_type,
                "source_id": e.source_id,
                "excerpt": e.excerpt,
                "metadata": e.metadata_json,
            }
            for e in evidence
        ],
        "created_at": utc_iso(item.created_at),
        "updated_at": utc_iso(item.updated_at),
    }


@router.get("/health", tags=["system"])
def api_health() -> dict[str, str]:
    return {"status": "ok", "service": "opsbridge-api", "version": "0.1.0"}


@router.post("/seed/import", tags=["seed"])
@router.post("/ingestion/import", tags=["ingestion"])
def seed_import(
    _: Principal = Depends(require_operator),
    db: Session = Depends(get_db),
) -> dict:
    try:
        return import_sample_data(db)
    except SeedValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except SQLAlchemyError as exc:
        logger.exception("Sample data import failed during database persistence")
        raise HTTPException(status_code=500, detail="Sample import failed due to a database error.") from exc


@router.get("/overview", tags=["overview"])
def overview(
    _: Principal = Depends(current_principal),
    db: Session = Depends(get_db),
) -> dict:
    exceptions = db.scalars(select(ExceptionRecord)).all()
    active = [item for item in exceptions if item.status == "open"]
    delayed_pos = [item for item in active if item.exception_type == "SUPPLIER_DELAY"]
    shortage_skus = {
        item.calculation.get("sku")
        for item in active
        if item.exception_type == "STOCK_SHORTAGE"
    }
    at_risk: set[str] = set()
    for delay in delayed_pos:
        po = db.get(PurchaseOrder, delay.calculation["po_id"])
        if po is None:
            continue
        eta = delay.calculation.get("revised_eta")
        sku_list = db.scalars(select(PurchaseOrderItem.sku).where(PurchaseOrderItem.po_id == po.po_id)).all()
        for sku in set(sku_list) & shortage_skus:
            orders = db.execute(
                select(SalesOrder.order_id, SalesOrder.required_by)
                .join(OrderItem, SalesOrder.order_id == OrderItem.order_id)
                .where(OrderItem.sku == sku, SalesOrder.status.in_(("open", "confirmed", "processing")))
            ).all()
            at_risk.update(order_id for order_id, required_by in orders if required_by.isoformat() < eta)
    audit_rows = db.scalars(select(AuditLog).order_by(AuditLog.created_at.desc()).limit(5)).all()
    recent_activity = [
        {
            "audit_id": row.audit_id,
            "actor_id": row.actor_id,
            "event_type": row.event_type,
            "entity_type": row.entity_type,
            "entity_id": row.entity_id,
            "previous_state": row.previous_state,
            "new_state": row.new_state,
            "created_at": utc_iso(row.created_at),
        }
        for row in audit_rows
    ]
    if not recent_activity:
        recent_activity = [
            {
                "event_type": "EXCEPTION_DETECTED",
                "entity_type": "exception",
                "entity_id": item.exception_id,
                "summary": item.summary,
                "created_at": utc_iso(item.created_at),
            }
            for item in sorted(exceptions, key=lambda row: row.created_at, reverse=True)[:5]
        ]

    supplier_performance = []
    for supplier in db.scalars(select(Supplier).order_by(Supplier.name)).all():
        purchase_orders = db.scalars(
            select(PurchaseOrder).where(PurchaseOrder.supplier_id == supplier.supplier_id)
        ).all()
        supplier_delays = [item for item in delayed_pos if item.calculation.get("po_id") in {po.po_id for po in purchase_orders}]
        open_pos = sum(po.status.lower() not in {"closed", "cancelled", "received"} for po in purchase_orders)
        supplier_performance.append(
            {
                "supplier_id": supplier.supplier_id,
                "name": supplier.name,
                "status": "delayed" if supplier_delays else supplier.status,
                "open_pos": open_pos,
                "delayed_purchase_orders": len(supplier_delays),
                "delivery_signal": (
                    f"{len(supplier_delays)} delayed purchase order(s)"
                    if supplier_delays else "No current PO delay detected"
                ),
                "performance_basis": "Current imported PO ETA signals; historical on-time rate is not available.",
            }
        )

    return {
        "open_exceptions": len(active),
        "total_exceptions": len(exceptions),
        "at_risk_orders": len(at_risk),
        "delayed_purchase_orders": len(delayed_pos),
        "invoice_mismatches": sum(item.exception_type == "INVOICE_MISMATCH" for item in active),
        "by_severity": {
            severity: sum(item.severity == severity for item in active)
            for severity in ("high", "medium", "low")
        },
        "recent_activity": recent_activity,
        "supplier_performance": supplier_performance,
        "last_refresh": max((utc_iso(item.created_at) for item in exceptions), default=None),
        "agent_mode": "deterministic_fallback",
    }


@router.get("/exceptions", tags=["exceptions"])
def list_exceptions(
    status: str | None = None,
    type: str | None = None,
    severity: str | None = None,
    sku: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _: Principal = Depends(current_principal),
    db: Session = Depends(get_db),
) -> dict:
    query = select(ExceptionRecord)
    if status:
        query = query.where(ExceptionRecord.status == status)
    if type:
        query = query.where(ExceptionRecord.exception_type == type.upper())
    if severity:
        query = query.where(ExceptionRecord.severity == severity.lower())
    records = db.scalars(query.order_by(ExceptionRecord.created_at.desc(), ExceptionRecord.exception_id)).all()
    if sku:
        records = [item for item in records if sku in item.entity_refs or item.calculation.get("sku") == sku]
    total = len(records)
    return {"items": [_exception_json(db, item) for item in records[offset:offset + limit]], "total": total}


@router.get("/exceptions/{exception_id}", tags=["exceptions"])
def get_exception(
    exception_id: str,
    _: Principal = Depends(current_principal),
    db: Session = Depends(get_db),
) -> dict:
    item = db.get(ExceptionRecord, exception_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Exception not found.")
    return _exception_json(db, item)
