from __future__ import annotations

from pydantic import BaseModel, Field

from app.schemas.ai_analysis import AIAnalysisResponse
from app.schemas.inbox_item import InboxItemResponse
from app.schemas.reminder import ReminderResponse


class DashboardMetrics(BaseModel):
    total_items: int = 0
    processing_items: int = 0
    completed_items: int = 0
    archived_items: int = 0
    upcoming_reminders: int = 0
    high_priority_items: int = 0


class ItemTypeDistribution(BaseModel):
    item_type: str
    count: int


class StatusDistribution(BaseModel):
    status: str
    count: int


class DailyTrendPoint(BaseModel):
    date: str
    count: int


class TopTagPoint(BaseModel):
    id: int
    name: str
    color: str
    count: int


class ReminderTypeDistribution(BaseModel):
    remind_type: str
    count: int


class DashboardOverviewResponse(BaseModel):
    metrics: DashboardMetrics
    type_distribution: list[ItemTypeDistribution] = Field(default_factory=list)
    status_distribution: list[StatusDistribution] = Field(default_factory=list)
    daily_trend: list[DailyTrendPoint] = Field(default_factory=list)
    top_tags: list[TopTagPoint] = Field(default_factory=list)
    reminder_type_distribution: list[ReminderTypeDistribution] = Field(default_factory=list)
    upcoming_reminders: list[ReminderResponse] = Field(default_factory=list)
    recent_items: list[InboxItemResponse] = Field(default_factory=list)
    recent_ai_results: list[AIAnalysisResponse] = Field(default_factory=list)
    high_priority_items: list[InboxItemResponse] = Field(default_factory=list)
