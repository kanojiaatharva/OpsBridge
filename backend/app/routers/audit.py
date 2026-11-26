from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth import Principal, current_principal
from app.database import get_db
from app.models import AuditLog
from app.utils import utc_iso

router = APIRouter()


@router.get("/audit-logs", tags=["audit"])
def list_audit_logs(
    action_id: str | None = None,
    actor_id: str | None = None,
    event_type: str | None = None,
    from_time: datetime | None = None,
    to_time: datetime | None = None,
    limit: int = 50,
    offset: int = 0,
    _: Principal = Depends(current_principal),
    db: Session = Depends(get_db),
) -> dict:
    if limit < 1 or limit > 500 or offset < 0:
        raise HTTPException(status_code=422, detail="limit must be 1..500 and offset must be non-negative.")
    if (from_time and from_time.tzinfo is None) or (to_time and to_time.tzinfo is None):
        raise HTTPException(status_code=422, detail="from_time and to_time must include a timezone.")
    if from_time and to_time and from_time > to_time:
        raise HTTPException(status_code=422, detail="from_time must be earlier than to_time.")
    if from_time:
        from_time = from_time.astimezone(timezone.utc)
    if to_time:
        to_time = to_time.astimezone(timezone.utc)
    query = select(AuditLog)
    if action_id:
        query = query.where(AuditLog.entity_type == "action", AuditLog.entity_id == action_id)
    if actor_id:
        query = query.where(AuditLog.actor_id == actor_id)
    if event_type:
        query = query.where(AuditLog.event_type == event_type)
    if from_time:
        query = query.where(AuditLog.created_at >= from_time)
    if to_time:
        query = query.where(AuditLog.created_at <= to_time)
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.scalars(
        query.order_by(AuditLog.created_at.desc(), AuditLog.audit_id.desc()).offset(offset).limit(limit)
    ).all()
    return {
        "items": [
            {
                "audit_id": row.audit_id,
                "actor_id": row.actor_id,
                "event_type": row.event_type,
                "entity_type": row.entity_type,
                "entity_id": row.entity_id,
                "action_id": row.entity_id if row.entity_type == "action" else None,
                "previous_state": row.previous_state,
                "new_state": row.new_state,
                "correlation_id": row.correlation_id,
                "details": row.details,
                "created_at": utc_iso(row.created_at),
            }
            for row in rows
        ],
        "total": total,
    }
