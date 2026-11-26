import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth import Principal, current_principal, require_operator
from app.database import get_db
from app.models import ActionProposal, AuditLog, Investigation
from app.schemas import ActionRequest, DecisionRequest
from app.utils import utc_iso

router = APIRouter()


def _action_json(item: ActionProposal) -> dict:
    return {
        "action_id": item.action_id,
        "investigation_id": item.investigation_id,
        "action_type": item.action_type,
        "status": item.status,
        "target_ref": item.target_ref,
        "payload": item.payload,
        "created_by": item.created_by,
        "approved_by": item.approved_by,
        "execution_result": item.execution_result,
        "created_at": utc_iso(item.created_at),
        "decided_at": utc_iso(item.decided_at) if item.decided_at else None,
        "executed_at": utc_iso(item.executed_at) if item.executed_at else None,
    }


def _audit(
    db: Session,
    request: Request,
    actor_id: str,
    event_type: str,
    item: ActionProposal,
    previous: str | None,
    new: str | None,
    details: dict | None = None,
) -> None:
    db.add(
        AuditLog(
            actor_id=actor_id,
            event_type=event_type,
            entity_type="action",
            entity_id=item.action_id,
            previous_state=previous,
            new_state=new,
            correlation_id=getattr(request.state, "correlation_id", None),
            details=details or {},
        )
    )


@router.post("/actions", tags=["actions"])
def create_action(
    request: ActionRequest,
    http_request: Request,
    principal: Principal = Depends(current_principal),
    db: Session = Depends(get_db),
) -> dict:
    if request.investigation_id and db.get(Investigation, request.investigation_id) is None:
        raise HTTPException(status_code=404, detail="Investigation not found.")
    if not request.payload:
        raise HTTPException(status_code=422, detail="Action payload must not be empty.")
    action_id = f"ACT-{uuid.uuid4().hex[:12].upper()}"
    item = ActionProposal(
        action_id=action_id,
        investigation_id=request.investigation_id,
        action_type=request.action_type,
        status="pending",
        target_ref=request.target_ref,
        payload=request.payload,
        created_by=principal.actor_id,
        idempotency_key=f"action-create:{action_id}",
    )
    db.add(item)
    _audit(db, http_request, principal.actor_id, "ACTION_PROPOSED", item, None, "pending")
    db.commit()
    db.refresh(item)
    return _action_json(item)


@router.get("/actions", tags=["actions"])
def list_actions(
    status: str | None = None,
    limit: int = 50,
    offset: int = 0,
    _: Principal = Depends(current_principal),
    db: Session = Depends(get_db),
) -> dict:
    if limit < 1 or limit > 200 or offset < 0:
        raise HTTPException(status_code=422, detail="limit must be 1..200 and offset must be non-negative.")
    query = select(ActionProposal)
    if status:
        query = query.where(ActionProposal.status == status.lower())
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    items = db.scalars(query.order_by(ActionProposal.created_at.desc()).offset(offset).limit(limit)).all()
    return {"items": [_action_json(item) for item in items], "total": total}


@router.get("/actions/{action_id}", tags=["actions"])
def get_action(
    action_id: str,
    _: Principal = Depends(current_principal),
    db: Session = Depends(get_db),
) -> dict:
    item = db.get(ActionProposal, action_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Action not found.")
    return _action_json(item)


@router.post("/actions/{action_id}/decision", tags=["actions"])
def decide_action(
    action_id: str,
    decision: DecisionRequest,
    request: Request,
    principal: Principal = Depends(require_operator),
    db: Session = Depends(get_db),
) -> dict:
    item = db.scalar(select(ActionProposal).where(ActionProposal.action_id == action_id).with_for_update())
    if item is None:
        raise HTTPException(status_code=404, detail="Action not found.")
    target_state = "approved" if decision.decision == "approve" else "rejected"
    if item.status == target_state:
        return _action_json(item)
    if item.status != "pending":
        raise HTTPException(status_code=409, detail=f"Cannot {decision.decision} an action in {item.status} state.")
    previous = item.status
    item.status = target_state
    item.decided_at = datetime.now(timezone.utc)
    if target_state == "approved":
        item.approved_by = principal.actor_id
    _audit(
        db, request, principal.actor_id,
        "ACTION_APPROVED" if target_state == "approved" else "ACTION_REJECTED",
        item, previous, target_state, {"comment": decision.comment} if decision.comment else {},
    )
    db.commit()
    db.refresh(item)
    return _action_json(item)


@router.post("/actions/{action_id}/execute", tags=["actions"])
def execute_action(
    action_id: str,
    request: Request,
    principal: Principal = Depends(require_operator),
    db: Session = Depends(get_db),
) -> dict:
    item = db.scalar(select(ActionProposal).where(ActionProposal.action_id == action_id).with_for_update())
    if item is None:
        raise HTTPException(status_code=404, detail="Action not found.")
    if item.status == "executed":
        return _action_json(item)
    if item.status != "approved":
        raise HTTPException(status_code=409, detail="Only an approved action can be executed.")
    previous = item.status
    item.status = "executed"
    item.executed_at = datetime.now(timezone.utc)
    item.execution_result = {
        "mode": "sandbox",
        "status": "simulated",
        "sandbox_ref": f"SBX-{item.action_id}",
        "message": "Recorded locally; no external system or supplier was contacted.",
    }
    _audit(db, request, principal.actor_id, "ACTION_EXECUTED", item, previous, item.status,
           {"execution_result": item.execution_result})
    db.commit()
    db.refresh(item)
    return _action_json(item)
