import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import Principal, current_principal
from app.database import get_db
from app.models import (
    ExceptionRecord,
    Investigation,
    OrderItem,
    PurchaseOrder,
    PurchaseOrderItem,
    SalesOrder,
)
from app.schemas import InvestigationRequest
from app.routers.core import _exception_json

router = APIRouter()


@router.post("/investigations", tags=["investigations"])
def create_investigation(
    request: InvestigationRequest,
    principal: Principal = Depends(current_principal),
    db: Session = Depends(get_db),
) -> dict:
    exceptions = db.scalars(select(ExceptionRecord).where(ExceptionRecord.status == "open")).all()
    findings: list[dict] = []
    for index, exception in enumerate(exceptions, start=1):
        data = _exception_json(db, exception)
        claim = exception.summary
        if exception.exception_type == "STOCK_SHORTAGE":
            claim = (
                f"The current {exception.calculation['sku']} demand snapshot exceeds available inventory by "
                f"{exception.calculation['shortage']} units."
            )
        elif exception.exception_type == "SUPPLIER_DELAY":
            claim = (
                f"{exception.calculation['po_id']} supplier information reports arrival "
                f"{exception.calculation['revised_eta']}, later than the PO promise "
                f"of {exception.calculation['promised_arrival']}."
            )
        elif exception.exception_type == "INVOICE_MISMATCH":
            claim = (
                f"{exception.calculation['invoice_id']} lists {exception.calculation['currency']} "
                f"{exception.calculation['invoice_unit_price']} per unit for {exception.calculation['sku']}; "
                f"the PO lists {exception.calculation['currency']} "
                f"{exception.calculation['po_unit_price']} per unit."
            )
        findings.append(
            {
                "finding_id": f"F-{index:03d}",
                "finding_type": exception.exception_type,
                "claim": claim,
                "confidence": "high",
                "evidence_ids": data["evidence_ids"],
                "calculation": exception.calculation,
            }
        )

    at_risk_orders: list[dict] = []
    horizon_end = datetime.now(timezone.utc) + timedelta(hours=request.time_horizon_hours)
    shortage_skus = {
        exception.calculation.get("sku")
        for exception in exceptions
        if exception.exception_type == "STOCK_SHORTAGE"
    }
    delays = [e for e in exceptions if e.exception_type == "SUPPLIER_DELAY"]
    for delay in delays:
        po = db.get(PurchaseOrder, delay.calculation["po_id"])
        if po is None:
            continue
        eta = delay.calculation["revised_eta"]
        for sku in set(db.scalars(select(PurchaseOrderItem.sku).where(PurchaseOrderItem.po_id == po.po_id)).all()) & shortage_skus:
            orders = db.execute(
                select(SalesOrder, OrderItem.quantity)
                .join(OrderItem, SalesOrder.order_id == OrderItem.order_id)
                .where(OrderItem.sku == sku, SalesOrder.status.in_(("open", "confirmed", "processing")))
            ).all()
            for order, quantity in orders:
                required = datetime.combine(order.required_by, datetime.min.time(), timezone.utc)
                if required <= horizon_end and order.required_by.isoformat() < eta:
                    at_risk_orders.append(
                        {
                            "order_id": order.order_id,
                            "sku": sku,
                            "quantity": quantity,
                            "required_by": order.required_by.isoformat(),
                            "revised_eta": eta,
                            "risk": "may_be_affected",
                        }
                    )

    if at_risk_orders:
        ids = sorted({row["order_id"] for row in at_risk_orders})
        findings.append(
            {
                "finding_id": f"F-{len(findings) + 1:03d}",
                "finding_type": "ORDER_RISK",
                "claim": f"{len(ids)} customer orders may be affected by the delayed inbound shipment.",
                "confidence": "medium",
                "evidence_ids": sorted(
                    {
                        evidence_id
                        for item in exceptions
                        if item.exception_type in {"STOCK_SHORTAGE", "SUPPLIER_DELAY"}
                        for evidence_id in _exception_json(db, item)["evidence_ids"]
                    }
                ),
                "calculation": {"at_risk_orders": at_risk_orders, "time_horizon_hours": request.time_horizon_hours},
            }
        )
    limitations = [
        "The demo data does not model warehouse reservations, allocation, or order priority.",
        "Supplier communications and sandbox actions are synthetic; customer orders may be at risk, not confirmed late.",
    ]
    summary = (
        f"{len({row['order_id'] for row in at_risk_orders})} customer orders may be affected by a delayed inbound shipment."
        if at_risk_orders
        else f"Deterministic review produced {len(findings)} evidence-backed finding(s)."
    )
    result = {
        "investigation_id": f"INVEST-{uuid.uuid4().hex[:12].upper()}",
        "status": "completed",
        "question": request.question,
        "time_horizon_hours": request.time_horizon_hours,
        "summary": summary,
        "findings": findings,
        "at_risk_orders": at_risk_orders,
        "limitations": limitations,
        "recommended_actions": [
            "Request a partial shipment or revised allocation from the supplier."
        ] if at_risk_orders else [],
        "agent_mode": "mock_agent_mode",
        "context": request.context,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    db.add(
        Investigation(
            investigation_id=result["investigation_id"],
            question=request.question,
            status="completed",
            result=result,
            created_by=principal.actor_id,
        )
    )
    db.commit()
    return result


@router.get("/investigations/{investigation_id}", tags=["investigations"])
def get_investigation(
    investigation_id: str,
    _: Principal = Depends(current_principal),
    db: Session = Depends(get_db),
) -> dict:
    item = db.get(Investigation, investigation_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Investigation not found.")
    return item.result
