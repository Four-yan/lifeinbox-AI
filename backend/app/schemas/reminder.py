from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.inbox_item import PriorityLevel

ReminderStatus = Literal["pending", "done", "ignored", "expired"]
ReminderType = Literal["bill", "subscription", "delivery", "document", "appointment", "todo", "other"]


class ReminderCreate(BaseModel):
    item_id: int
    title: str = Field(min_length=1, max_length=255)
    remind_at: datetime | None = None
    due_at: datetime | None = None
    remind_type: ReminderType = "other"
    priority: PriorityLevel = "medium"
    reason: str = ""


class ReminderResponse(BaseModel):
    id: int
    user_id: int
    item_id: int
    title: str
    remind_at: datetime | None
    due_at: datetime | None
    status: ReminderStatus
    remind_type: ReminderType
    priority: PriorityLevel
    reason: str
    created_at: datetime | None
    updated_at: datetime | None

    model_config = {"from_attributes": True}


class ReminderListQuery(BaseModel):
    status: ReminderStatus | None = None
    remind_type: ReminderType | None = None
    priority: PriorityLevel | None = None
    start_date: datetime | None = None
    end_date: datetime | None = None
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=10, ge=1, le=100)


class PaginatedReminderResponse(BaseModel):
    total: int
    page: int
    page_size: int
    items: list[ReminderResponse]
