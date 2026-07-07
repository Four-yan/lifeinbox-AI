from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from fastapi import status
from sqlalchemy.orm import Session

from app.core.exceptions import BusinessException
from app.core.redis import invalidate_dashboard_cache
from app.models.inbox_item import InboxItem
from app.models.reminder import Reminder
from app.models.user import User
from app.repositories.inbox_item_repository import InboxItemRepository
from app.repositories.reminder_repository import ReminderRepository
from app.schemas.reminder import (
    PaginatedReminderResponse,
    ReminderCreate,
    ReminderListQuery,
    ReminderResponse,
)


class ReminderService:
    def __init__(self, db: Session):
        self.db = db
        self.repository = ReminderRepository(db)
        self.item_repository = InboxItemRepository(db)

    def create_reminder(self, current_user: User, payload: ReminderCreate) -> ReminderResponse:
        item = self.item_repository.get_by_id(payload.item_id)
        item = self._ensure_item_access(current_user, item)
        reminder = Reminder(
            user_id=current_user.id,
            item_id=item.id,
            title=payload.title,
            remind_at=payload.remind_at,
            due_at=payload.due_at,
            status="pending",
            remind_type=payload.remind_type,
            priority=payload.priority,
            reason=payload.reason,
        )
        created = self.repository.create(reminder)
        invalidate_dashboard_cache(created.user_id)
        return ReminderResponse.model_validate(created)

    def create_from_ai_result(self, item: InboxItem, parsed_result: dict[str, Any]) -> ReminderResponse | None:
        reminder_payload = parsed_result.get("reminder", {})
        remind_at = self._parse_datetime(reminder_payload.get("remind_at"))
        due_at = self._parse_datetime(parsed_result.get("entities", {}).get("due_at"))
        should_remind = bool(reminder_payload.get("should_remind"))
        if not should_remind or (remind_at is None and due_at is None):
            return None

        existing = self.repository.get_latest_active_by_item(item.id)
        fields = {
            "user_id": item.user_id,
            "item_id": item.id,
            "title": parsed_result.get("summary") or item.title,
            "remind_at": remind_at or due_at,
            "due_at": due_at,
            "status": "pending",
            "remind_type": self._normalize_remind_type(parsed_result.get("item_type")),
            "priority": parsed_result.get("priority", "medium"),
            "reason": reminder_payload.get("reason") or "",
        }
        if existing is not None:
            reminder = self.repository.update(existing, **fields)
        else:
            reminder = self.repository.create(Reminder(**fields))
        invalidate_dashboard_cache(reminder.user_id)
        return ReminderResponse.model_validate(reminder)

    def list_reminders(self, current_user: User, query: ReminderListQuery) -> PaginatedReminderResponse:
        scoped_user_id = None if current_user.role == "admin" else current_user.id
        items, total = self.repository.list_by_user(scoped_user_id, query)
        return PaginatedReminderResponse(
            total=total,
            page=query.page,
            page_size=query.page_size,
            items=[ReminderResponse.model_validate(item) for item in items],
        )

    def mark_done(self, current_user: User, reminder_id: int) -> ReminderResponse:
        reminder = self.repository.get_by_id(reminder_id)
        reminder = self._ensure_reminder_access(current_user, reminder)
        updated = self.repository.update(reminder, status="done")
        invalidate_dashboard_cache(updated.user_id)
        return ReminderResponse.model_validate(updated)

    def ignore_reminder(self, current_user: User, reminder_id: int) -> ReminderResponse:
        reminder = self.repository.get_by_id(reminder_id)
        reminder = self._ensure_reminder_access(current_user, reminder)
        updated = self.repository.update(reminder, status="ignored")
        invalidate_dashboard_cache(updated.user_id)
        return ReminderResponse.model_validate(updated)

    def delete_reminder(self, current_user: User, reminder_id: int) -> None:
        reminder = self.repository.get_by_id(reminder_id)
        reminder = self._ensure_reminder_access(current_user, reminder)
        self.repository.delete(reminder)
        invalidate_dashboard_cache(reminder.user_id)

    def scan_expired_reminders(self) -> int:
        now = datetime.now()
        reminders = self.repository.list_expirable_pending(now)
        updated = 0
        for reminder in reminders:
            self.repository.update(reminder, status="expired")
            invalidate_dashboard_cache(reminder.user_id)
            updated += 1
        return updated

    def get_upcoming_reminders(self, current_user: User, days: int = 7, limit: int = 10) -> list[ReminderResponse]:
        now = datetime.now()
        until = now + timedelta(days=days)
        scoped_user_id = None if current_user.role == "admin" else current_user.id
        reminders = self.repository.list_upcoming(scoped_user_id, now, until, limit)
        return [ReminderResponse.model_validate(reminder) for reminder in reminders]

    def _ensure_item_access(self, current_user: User, item: InboxItem | None) -> InboxItem:
        if item is None:
            raise BusinessException("Inbox item not found.", status_code=status.HTTP_404_NOT_FOUND)
        if current_user.role != "admin" and item.user_id != current_user.id:
            raise BusinessException("Inbox item not found.", status_code=status.HTTP_404_NOT_FOUND)
        return item

    def _ensure_reminder_access(self, current_user: User, reminder: Reminder | None) -> Reminder:
        if reminder is None:
            raise BusinessException("Reminder not found.", status_code=status.HTTP_404_NOT_FOUND)
        if current_user.role != "admin" and reminder.user_id != current_user.id:
            raise BusinessException("Reminder not found.", status_code=status.HTTP_404_NOT_FOUND)
        return reminder

    def _parse_datetime(self, value: Any) -> datetime | None:
        if value in (None, ""):
            return None
        if isinstance(value, datetime):
            return value
        text = str(value).strip().replace("T", " ")
        for fmt in (
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%d %H:%M",
            "%Y/%m/%d %H:%M:%S",
            "%Y/%m/%d %H:%M",
            "%Y-%m-%d",
            "%Y/%m/%d",
        ):
            try:
                parsed = datetime.strptime(text, fmt)
                if fmt in {"%Y-%m-%d", "%Y/%m/%d"}:
                    return parsed.replace(hour=0, minute=0, second=0, microsecond=0)
                return parsed
            except ValueError:
                continue
        try:
            return datetime.fromisoformat(text)
        except ValueError:
            return None

    def _normalize_remind_type(self, value: Any) -> str:
        allowed = {"bill", "subscription", "delivery", "document", "appointment", "todo", "other"}
        candidate = str(value or "other")
        return candidate if candidate in allowed else "other"
