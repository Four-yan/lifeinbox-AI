from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.core.redis import get_cache_json, get_dashboard_cache_key, set_cache_json
from app.models.inbox_item import InboxItem
from app.models.user import User
from app.repositories.dashboard_repository import DashboardRepository
from app.repositories.reminder_repository import ReminderRepository
from app.schemas.ai_analysis import AIAnalysisResponse
from app.schemas.dashboard import (
    DailyTrendPoint,
    DashboardMetrics,
    DashboardOverviewResponse,
    ItemTypeDistribution,
    ReminderTypeDistribution,
    StatusDistribution,
    TopTagPoint,
)
from app.schemas.inbox_item import InboxItemResponse
from app.schemas.reminder import ReminderResponse
from app.services.tag_service import TagService


class DashboardService:
    CACHE_TTL_SECONDS = 60

    def __init__(self, db: Session):
        self.db = db
        self.repository = DashboardRepository(db)
        self.reminder_repository = ReminderRepository(db)
        self.tag_service = TagService(db)

    def get_overview(self, current_user: User) -> DashboardOverviewResponse:
        cache_key = get_dashboard_cache_key(current_user.id)
        cached = get_cache_json(cache_key)
        if isinstance(cached, dict):
            return DashboardOverviewResponse.model_validate(cached)

        now = datetime.now()
        upcoming_until = now + timedelta(days=7)
        trend_start = (now - timedelta(days=29)).replace(hour=0, minute=0, second=0, microsecond=0)

        metrics = DashboardMetrics(
            total_items=self.repository.count_items(current_user.id),
            processing_items=self.repository.count_items_by_status(current_user.id, "processing"),
            completed_items=self.repository.count_items_by_status(current_user.id, "completed"),
            archived_items=self.repository.count_items_by_status(current_user.id, "archived"),
            upcoming_reminders=self.repository.count_upcoming_reminders(current_user.id, now, upcoming_until),
            high_priority_items=self.repository.count_high_priority_items(current_user.id),
        )

        trend_map = {day: count for day, count in self.repository.get_daily_trend(current_user.id, trend_start)}
        daily_trend = [
            DailyTrendPoint(date=(trend_start + timedelta(days=index)).date().isoformat(), count=trend_map.get((trend_start + timedelta(days=index)).date().isoformat(), 0))
            for index in range(30)
        ]

        upcoming_reminders = self.reminder_repository.list_upcoming(current_user.id, now, upcoming_until, limit=10)
        payload = DashboardOverviewResponse(
            metrics=metrics,
            type_distribution=[
                ItemTypeDistribution(item_type=item_type, count=count)
                for item_type, count in self.repository.get_type_distribution(current_user.id)
            ],
            status_distribution=[
                StatusDistribution(status=status_value, count=count)
                for status_value, count in self.repository.get_status_distribution(current_user.id)
            ],
            daily_trend=daily_trend,
            top_tags=[
                TopTagPoint(id=tag.id, name=tag.name, color=tag.color, count=count)
                for tag, count in self.repository.get_top_tags(current_user.id, limit=10)
            ],
            reminder_type_distribution=[
                ReminderTypeDistribution(remind_type=remind_type, count=count)
                for remind_type, count in self.repository.get_reminder_type_distribution(current_user.id)
            ],
            upcoming_reminders=[ReminderResponse.model_validate(reminder) for reminder in upcoming_reminders],
            recent_items=[self._build_item_response(item) for item in self.repository.get_recent_items(current_user.id, limit=10)],
            recent_ai_results=[
                AIAnalysisResponse.model_validate(result)
                for result in self.repository.get_recent_ai_results(current_user.id, limit=10)
            ],
            high_priority_items=[
                self._build_item_response(item)
                for item in self.repository.get_high_priority_items(current_user.id, limit=10)
            ],
        )
        set_cache_json(cache_key, payload.model_dump(mode="json"), self.CACHE_TTL_SECONDS)
        return payload

    def _build_item_response(self, item: InboxItem) -> InboxItemResponse:
        payload = InboxItemResponse.model_validate(item).model_dump()
        payload["tags"] = [tag.model_dump() for tag in self.tag_service.get_item_tags(item.id)]
        return InboxItemResponse(**payload)
