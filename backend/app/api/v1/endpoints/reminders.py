from datetime import datetime

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, get_db_session
from app.models.user import User
from app.schemas.common import ApiResponse
from app.schemas.reminder import (
    PaginatedReminderResponse,
    ReminderCreate,
    ReminderListQuery,
    ReminderResponse,
)
from app.services.reminder_service import ReminderService

router = APIRouter()


@router.get("", response_model=ApiResponse[PaginatedReminderResponse])
def list_reminders(
    status_filter: str | None = Query(default=None, alias="status"),
    remind_type: str | None = Query(default=None),
    priority: str | None = Query(default=None),
    start_date: datetime | None = Query(default=None),
    end_date: datetime | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    query = ReminderListQuery(
        status=status_filter,
        remind_type=remind_type,
        priority=priority,
        start_date=start_date,
        end_date=end_date,
        page=page,
        page_size=page_size,
    )
    payload = ReminderService(db).list_reminders(current_user, query)
    return ApiResponse(message="Reminders fetched successfully.", data=payload)


@router.get("/upcoming", response_model=ApiResponse[list[ReminderResponse]])
def get_upcoming_reminders(
    days: int = Query(default=7, ge=1, le=365),
    limit: int = Query(default=10, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    reminders = ReminderService(db).get_upcoming_reminders(current_user, days=days, limit=limit)
    return ApiResponse(message="Upcoming reminders fetched successfully.", data=reminders)


@router.post("", response_model=ApiResponse[ReminderResponse], status_code=status.HTTP_201_CREATED)
def create_reminder(
    payload: ReminderCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    reminder = ReminderService(db).create_reminder(current_user, payload)
    return ApiResponse(message="Reminder created successfully.", data=reminder)


@router.put("/{reminder_id}/done", response_model=ApiResponse[ReminderResponse])
def mark_reminder_done(
    reminder_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    reminder = ReminderService(db).mark_done(current_user, reminder_id)
    return ApiResponse(message="Reminder marked as done.", data=reminder)


@router.put("/{reminder_id}/ignore", response_model=ApiResponse[ReminderResponse])
def ignore_reminder(
    reminder_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    reminder = ReminderService(db).ignore_reminder(current_user, reminder_id)
    return ApiResponse(message="Reminder ignored successfully.", data=reminder)


@router.delete("/{reminder_id}", response_model=ApiResponse[dict])
def delete_reminder(
    reminder_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    ReminderService(db).delete_reminder(current_user, reminder_id)
    return ApiResponse(message="Reminder deleted successfully.", data={"id": reminder_id})
