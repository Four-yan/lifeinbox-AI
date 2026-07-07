from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

from app.schemas.inbox_item import ItemType, PriorityLevel

RiskLevel = Literal["none", "low", "medium", "high"]


class AIEntities(BaseModel):
    amount: str | None = None
    currency: str | None = None
    merchant: str | None = None
    order_no: str | None = None
    tracking_no: str | None = None
    document_name: str | None = None
    person_name: str | None = None
    phone: str | None = None
    address: str | None = None
    occurred_at: str | None = None
    due_at: str | None = None


class AIReminder(BaseModel):
    should_remind: bool = False
    remind_at: str | None = None
    reason: str = ""


class AIParsedResult(BaseModel):
    item_type: ItemType = "other"
    summary: str = ""
    priority: PriorityLevel = "medium"
    entities: AIEntities = Field(default_factory=AIEntities)
    reminder: AIReminder = Field(default_factory=AIReminder)
    tags: list[str] = Field(default_factory=list)
    risk_level: RiskLevel = "none"
    risk_reason: str = ""


class AIAnalysisResponse(BaseModel):
    id: int
    item_id: int
    user_id: int
    provider: str
    model_name: str
    prompt_version: str
    input_tokens: int
    output_tokens: int
    raw_response: str
    parsed_result: dict[str, Any]
    item_type: ItemType
    summary: str
    priority: PriorityLevel
    entities_json: dict[str, Any]
    tags_json: list[str]
    risk_level: RiskLevel
    risk_reason: str
    created_at: datetime | None

    model_config = {"from_attributes": True}
