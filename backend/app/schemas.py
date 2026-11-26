from typing import Any, Literal

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=1, max_length=200)


class InvestigationRequest(BaseModel):
    question: str = Field(min_length=3, max_length=2000)
    time_horizon_hours: int = Field(default=72, ge=1, le=24 * 90)
    context: dict[str, Any] = Field(default_factory=dict)


class ActionRequest(BaseModel):
    investigation_id: str | None = None
    action_type: Literal["DRAFT_SUPPLIER_EMAIL", "CREATE_FOLLOWUP_TASK"]
    target_ref: str | None = Field(default=None, max_length=200)
    payload: dict[str, Any]


class DecisionRequest(BaseModel):
    decision: Literal["approve", "reject"]
    comment: str | None = Field(default=None, max_length=2000)
