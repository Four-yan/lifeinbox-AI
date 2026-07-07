from __future__ import annotations

from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.inbox_ai_result import InboxAIResult
from app.models.inbox_item import InboxItem
from app.models.item_tag import ItemTag
from app.models.reminder import Reminder
from app.models.tag import Tag


class DashboardRepository:
    def __init__(self, db: Session):
        self.db = db

    def count_items(self, user_id: int) -> int:
        stmt = select(func.count(InboxItem.id)).where(InboxItem.user_id == user_id)
        return int(self.db.scalar(stmt) or 0)

    def count_items_by_status(self, user_id: int, status_value: str) -> int:
        stmt = select(func.count(InboxItem.id)).where(
            InboxItem.user_id == user_id,
            InboxItem.status == status_value,
        )
        return int(self.db.scalar(stmt) or 0)

    def count_high_priority_items(self, user_id: int) -> int:
        stmt = select(func.count(InboxItem.id)).where(
            InboxItem.user_id == user_id,
            InboxItem.priority == "high",
            InboxItem.status != "archived",
        )
        return int(self.db.scalar(stmt) or 0)

    def count_upcoming_reminders(self, user_id: int, now: datetime, until: datetime) -> int:
        schedule_at = func.coalesce(Reminder.remind_at, Reminder.due_at)
        stmt = select(func.count(Reminder.id)).where(
            Reminder.user_id == user_id,
            Reminder.status == "pending",
            schedule_at.is_not(None),
            schedule_at >= now,
            schedule_at <= until,
        )
        return int(self.db.scalar(stmt) or 0)

    def get_type_distribution(self, user_id: int) -> list[tuple[str, int]]:
        stmt = (
            select(func.coalesce(InboxItem.item_type, "other"), func.count(InboxItem.id))
            .where(InboxItem.user_id == user_id)
            .group_by(func.coalesce(InboxItem.item_type, "other"))
            .order_by(func.count(InboxItem.id).desc(), func.coalesce(InboxItem.item_type, "other").asc())
        )
        return [(item_type, int(count)) for item_type, count in self.db.execute(stmt).all()]

    def get_status_distribution(self, user_id: int) -> list[tuple[str, int]]:
        stmt = (
            select(InboxItem.status, func.count(InboxItem.id))
            .where(InboxItem.user_id == user_id)
            .group_by(InboxItem.status)
            .order_by(func.count(InboxItem.id).desc(), InboxItem.status.asc())
        )
        return [(status, int(count)) for status, count in self.db.execute(stmt).all()]

    def get_daily_trend(self, user_id: int, start_at: datetime) -> list[tuple[str, int]]:
        stmt = (
            select(func.date(InboxItem.created_at), func.count(InboxItem.id))
            .where(InboxItem.user_id == user_id, InboxItem.created_at >= start_at)
            .group_by(func.date(InboxItem.created_at))
            .order_by(func.date(InboxItem.created_at).asc())
        )
        return [(str(day), int(count)) for day, count in self.db.execute(stmt).all()]

    def get_top_tags(self, user_id: int, limit: int = 10) -> list[tuple[Tag, int]]:
        stmt = (
            select(Tag, func.count(ItemTag.id))
            .join(ItemTag, ItemTag.tag_id == Tag.id)
            .where(Tag.user_id == user_id)
            .group_by(Tag.id)
            .order_by(func.count(ItemTag.id).desc(), Tag.created_at.asc(), Tag.id.asc())
            .limit(limit)
        )
        return [(tag, int(count)) for tag, count in self.db.execute(stmt).all()]

    def get_reminder_type_distribution(self, user_id: int) -> list[tuple[str, int]]:
        stmt = (
            select(Reminder.remind_type, func.count(Reminder.id))
            .where(Reminder.user_id == user_id)
            .group_by(Reminder.remind_type)
            .order_by(func.count(Reminder.id).desc(), Reminder.remind_type.asc())
        )
        return [(remind_type, int(count)) for remind_type, count in self.db.execute(stmt).all()]

    def get_recent_items(self, user_id: int, limit: int = 10) -> list[InboxItem]:
        stmt = (
            select(InboxItem)
            .where(InboxItem.user_id == user_id)
            .order_by(InboxItem.created_at.desc(), InboxItem.id.desc())
            .limit(limit)
        )
        return list(self.db.scalars(stmt))

    def get_high_priority_items(self, user_id: int, limit: int = 10) -> list[InboxItem]:
        far_future = datetime(2999, 12, 31)
        stmt = (
            select(InboxItem)
            .where(
                InboxItem.user_id == user_id,
                InboxItem.priority == "high",
                InboxItem.status != "archived",
            )
            .order_by(func.coalesce(InboxItem.due_at, far_future).asc(), InboxItem.created_at.desc(), InboxItem.id.desc())
            .limit(limit)
        )
        return list(self.db.scalars(stmt))

    def get_recent_ai_results(self, user_id: int, limit: int = 10) -> list[InboxAIResult]:
        stmt = (
            select(InboxAIResult)
            .where(InboxAIResult.user_id == user_id)
            .order_by(InboxAIResult.created_at.desc(), InboxAIResult.id.desc())
            .limit(limit)
        )
        return list(self.db.scalars(stmt))
