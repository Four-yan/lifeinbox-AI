from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class TagCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    color: str = Field(default="#409EFF", min_length=4, max_length=20)


class TagUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    color: str | None = Field(default=None, min_length=4, max_length=20)


class TagResponse(BaseModel):
    id: int
    user_id: int
    name: str
    color: str
    created_at: datetime | None

    model_config = {"from_attributes": True}


class ItemTagAttachRequest(BaseModel):
    tag_ids: list[int] = Field(min_length=1)


class TagStatisticResponse(BaseModel):
    id: int
    name: str
    color: str
    item_count: int
