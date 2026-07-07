from __future__ import annotations

from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.reminder import Reminder
from app.schemas.reminder import ReminderListQuery


class ReminderRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, reminder: Reminder) -> Reminder:
        self.db.add(reminder)
        self.db.commit()
        self.db.refresh(reminder)
        return reminder

    def get_by_id(self, reminder_id: int) -> Reminder | None:
        return self.db.get(Reminder, reminder_id)

    def get_latest_active_by_item(self, item_id: int) -> Reminder | None:
        stmt = (
            select(Reminder)
            .where(Reminder.item_id == item_id, Reminder.status.in_(["pending", "ignored", "expired"]))
            .order_by(Reminder.updated_at.desc(), Reminder.id.desc())
        )
        return self.db.scalar(stmt)

    def list_by_user(self, user_id: int | None, query: ReminderListQuery) -> tuple[list[Reminder], int]:
        stmt = select(Reminder)
        count_stmt = select(func.count(Reminder.id))

        if user_id is not None:
            stmt = stmt.where(Reminder.user_id == user_id)
            count_stmt = count_stmt.where(Reminder.user_id == user_id)

        if query.status:
            stmt = stmt.where(Reminder.status == query.status)
            count_stmt = count_stmt.where(Reminder.status == query.status)
        if query.remind_type:
            stmt = stmt.where(Reminder.remind_type == query.remind_type)
            count_stmt = count_stmt.where(Reminder.remind_type == query.remind_type)
        if query.priority:
            stmt = stmt.where(Reminder.priority == query.priority)
            count_stmt = count_stmt.where(Reminder.priority == query.priority)
        if query.start_date:
            stmt = stmt.where(func.coalesce(Reminder.remind_at, Reminder.due_at) >= query.start_date)
            count_stmt = count_stmt.where(func.coalesce(Reminder.remind_at, Reminder.due_at) >= query.start_date)
        if query.end_date:
            stmt = stmt.where(func.coalesce(Reminder.remind_at, Reminder.due_at) <= query.end_date)
            count_stmt = count_stmt.where(func.coalesce(Reminder.remind_at, Reminder.due_at) <= query.end_date)

        total = self.db.scalar(count_stmt) or 0
        offset = (query.page - 1) * query.page_size
        items = list(
            self.db.scalars(
                stmt.order_by(func.coalesce(Reminder.remind_at, Reminder.due_at).asc(), Reminder.id.desc())
                .offset(offset)
                .limit(query.page_size)
            )
        )
        return items, total

    def list_upcoming(self, user_id: int | None, now: datetime, until: datetime, limit: int) -> list[Reminder]:
        stmt = select(Reminder).where(
            Reminder.status == "pending",
            func.coalesce(Reminder.remind_at, Reminder.due_at).is_not(None),
            func.coalesce(Reminder.remind_at, Reminder.due_at) >= now,
            func.coalesce(Reminder.remind_at, Reminder.due_at) <= until,
        )
        if user_id is not None:
            stmt = stmt.where(Reminder.user_id == user_id)
        stmt = stmt.order_by(func.coalesce(Reminder.remind_at, Reminder.due_at).asc(), Reminder.id.asc()).limit(limit)
        return list(self.db.scalars(stmt))

    def list_expirable_pending(self, now: datetime) -> list[Reminder]:
        stmt = select(Reminder).where(
            Reminder.status == "pending",
            Reminder.due_at.is_not(None),
            Reminder.due_at < now,
        )
        return list(self.db.scalars(stmt))

    def update(self, reminder: Reminder, **fields) -> Reminder:
        for field, value in fields.items():
            setattr(reminder, field, value)
        self.db.add(reminder)
        self.db.commit()
        self.db.refresh(reminder)
        return reminder

    def delete(self, reminder: Reminder) -> None:
        self.db.delete(reminder)
        self.db.commit()
