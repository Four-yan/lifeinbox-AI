from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.schemas.tag import TagResponse

SourceType = Literal["manual", "upload", "email", "api"]
ItemType = Literal[
    "bill",
    "delivery",
    "subscription",
    "document",
    "contract",
    "appointment",
    "todo",
    "notification",
    "other",
]
InboxStatus = Literal["processing", "completed", "failed", "archived"]
PriorityLevel = Literal["low", "medium", "high"]


class InboxItemCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    raw_content: str = Field(min_length=1)
    source_type: SourceType
    item_type: ItemType | None = None
    priority: PriorityLevel = "medium"
    occurred_at: datetime | None = None
    due_at: datetime | None = None


class InboxItemUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    raw_content: str | None = Field(default=None, min_length=1)
    source_type: SourceType | None = None
    item_type: ItemType | None = None
    status: InboxStatus | None = None
    priority: PriorityLevel | None = None
    summary: str | None = None
    occurred_at: datetime | None = None
    due_at: datetime | None = None


class InboxItemResponse(BaseModel):
    id: int
    user_id: int
    title: str
    raw_content: str
    source_type: SourceType
    item_type: ItemType | None
    status: InboxStatus
    priority: PriorityLevel
    summary: str | None
    occurred_at: datetime | None
    due_at: datetime | None
    tags: list[TagResponse] = Field(default_factory=list)
    created_at: datetime | None
    updated_at: datetime | None

    model_config = {"from_attributes": True}


class InboxItemListQuery(BaseModel):
    keyword: str | None = None
    item_type: ItemType | None = None
    status: InboxStatus | None = None
    priority: PriorityLevel | None = None
    tag_id: int | None = None
    start_date: datetime | None = None
    end_date: datetime | None = None
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=10, ge=1, le=100)

    @field_validator("keyword", "item_type", "status", "priority", mode="before")
    @classmethod
    def empty_string_to_none(cls, value: str | None):
        if value == "":
            return None
        return value


class PaginatedInboxItemResponse(BaseModel):
    total: int
    page: int
    page_size: int
    items: list[InboxItemResponse]
