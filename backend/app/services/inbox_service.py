from fastapi import status
from sqlalchemy.orm import Session

from app.core.exceptions import BusinessException
from app.core.redis import invalidate_dashboard_cache
from app.models.inbox_item import InboxItem
from app.models.user import User
from app.repositories.inbox_item_repository import InboxItemRepository
from app.schemas.inbox_item import (
    InboxItemCreate,
    InboxItemListQuery,
    InboxItemResponse,
    InboxItemUpdate,
    PaginatedInboxItemResponse,
)
from app.services.tag_service import TagService


class InboxService:
    def __init__(self, db: Session):
        self.db = db
        self.repository = InboxItemRepository(db)

    def create_item(self, current_user: User, payload: InboxItemCreate) -> InboxItemResponse:
        item = InboxItem(
            user_id=current_user.id,
            title=payload.title,
            raw_content=payload.raw_content,
            source_type=payload.source_type,
            item_type=payload.item_type,
            status="processing",
            priority=payload.priority,
            occurred_at=payload.occurred_at,
            due_at=payload.due_at,
            summary=None,
        )
        created = self.repository.create(item)
        invalidate_dashboard_cache(current_user.id)
        return self._build_response(created)

    def get_item_detail(self, current_user: User, item_id: int) -> InboxItemResponse:
        item = self.repository.get_by_id(item_id)
        item = self._ensure_access(current_user, item)
        return self._build_response(item)

    def list_items(self, current_user: User, query: InboxItemListQuery) -> PaginatedInboxItemResponse:
        scoped_user_id = None if current_user.role == "admin" else current_user.id
        items, total = self.repository.list_by_user(scoped_user_id, query)
        return PaginatedInboxItemResponse(
            total=total,
            page=query.page,
            page_size=query.page_size,
            items=[self._build_response(item) for item in items],
        )

    def update_item(self, current_user: User, item_id: int, payload: InboxItemUpdate) -> InboxItemResponse:
        item = self.repository.get_by_id(item_id)
        item = self._ensure_access(current_user, item)
        updated = self.repository.update(item, payload)
        invalidate_dashboard_cache(updated.user_id)
        return self._build_response(updated)

    def delete_item(self, current_user: User, item_id: int) -> None:
        item = self.repository.get_by_id(item_id)
        item = self._ensure_access(current_user, item)
        self.repository.delete(item)
        invalidate_dashboard_cache(item.user_id)

    def archive_item(self, current_user: User, item_id: int) -> InboxItemResponse:
        item = self.repository.get_by_id(item_id)
        item = self._ensure_access(current_user, item)
        updated = self.repository.update(item, InboxItemUpdate(status="archived"))
        invalidate_dashboard_cache(updated.user_id)
        return self._build_response(updated)

    def process_item(self, item_id: int) -> None:
        item = self.repository.get_by_id(item_id)
        if item is None:
            return
        self.repository.update(
            item,
            InboxItemUpdate(
                status="completed",
                summary=item.summary or item.raw_content[:180],
            ),
        )

    def _ensure_access(self, current_user: User, item: InboxItem | None) -> InboxItem:
        if item is None:
            raise BusinessException("Inbox item not found.", status_code=status.HTTP_404_NOT_FOUND)
        if current_user.role != "admin" and item.user_id != current_user.id:
            raise BusinessException("Inbox item not found.", status_code=status.HTTP_404_NOT_FOUND)
        return item

    def _build_response(self, item: InboxItem) -> InboxItemResponse:
        payload = InboxItemResponse.model_validate(item).model_dump()
        payload["tags"] = [tag.model_dump() for tag in TagService(self.db).get_item_tags(item.id)]
        return InboxItemResponse(**payload)
