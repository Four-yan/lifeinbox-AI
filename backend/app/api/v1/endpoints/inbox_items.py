from datetime import datetime

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, get_db_session
from app.models.user import User
from app.schemas.common import ApiResponse
from app.schemas.inbox_item import (
    InboxItemCreate,
    InboxItemListQuery,
    InboxItemResponse,
    InboxItemUpdate,
    PaginatedInboxItemResponse,
)
from app.services.inbox_service import InboxService

router = APIRouter()


@router.post("", response_model=ApiResponse[InboxItemResponse], status_code=status.HTTP_201_CREATED)
def create_inbox_item(
    payload: InboxItemCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    item = InboxService(db).create_item(current_user, payload)
    return ApiResponse(message="Inbox item created successfully.", data=item)


@router.get("", response_model=ApiResponse[PaginatedInboxItemResponse])
def list_inbox_items(
    keyword: str | None = Query(default=None),
    item_type: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    priority: str | None = Query(default=None),
    tag_id: int | None = Query(default=None),
    start_date: datetime | None = Query(default=None),
    end_date: datetime | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    query = InboxItemListQuery(
        keyword=keyword,
        item_type=item_type,
        status=status_filter,
        priority=priority,
        tag_id=tag_id,
        start_date=start_date,
        end_date=end_date,
        page=page,
        page_size=page_size,
    )
    payload = InboxService(db).list_items(current_user, query)
    return ApiResponse(message="Inbox items fetched successfully.", data=payload)


@router.get("/{item_id}", response_model=ApiResponse[InboxItemResponse])
def get_inbox_item(
    item_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    item = InboxService(db).get_item_detail(current_user, item_id)
    return ApiResponse(message="Inbox item fetched successfully.", data=item)


@router.put("/{item_id}", response_model=ApiResponse[InboxItemResponse])
def update_inbox_item(
    item_id: int,
    payload: InboxItemUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    item = InboxService(db).update_item(current_user, item_id, payload)
    return ApiResponse(message="Inbox item updated successfully.", data=item)


@router.delete("/{item_id}", response_model=ApiResponse[dict])
def delete_inbox_item(
    item_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    InboxService(db).delete_item(current_user, item_id)
    return ApiResponse(message="Inbox item deleted successfully.", data={"id": item_id})


@router.post("/{item_id}/archive", response_model=ApiResponse[InboxItemResponse])
def archive_inbox_item(
    item_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    item = InboxService(db).archive_item(current_user, item_id)
    return ApiResponse(message="Inbox item archived successfully.", data=item)
