from __future__ import annotations

from fastapi import status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import BusinessException
from app.core.redis import invalidate_dashboard_cache
from app.models.inbox_item import InboxItem
from app.models.item_tag import ItemTag
from app.models.tag import Tag
from app.models.user import User
from app.repositories.inbox_item_repository import InboxItemRepository
from app.repositories.tag_repository import TagRepository
from app.schemas.tag import TagCreate, TagResponse, TagStatisticResponse, TagUpdate


class TagService:
    def __init__(self, db: Session):
        self.db = db
        self.repository = TagRepository(db)
        self.item_repository = InboxItemRepository(db)

    def create_tag(self, current_user: User, payload: TagCreate) -> TagResponse:
        normalized_name = payload.name.strip()
        existing = self.repository.get_by_name(current_user.id, normalized_name)
        if existing is not None:
            raise BusinessException("Tag name already exists.", status_code=status.HTTP_400_BAD_REQUEST)
        tag = Tag(user_id=current_user.id, name=normalized_name, color=payload.color.strip())
        created = self.repository.create(tag)
        invalidate_dashboard_cache(created.user_id)
        return TagResponse.model_validate(created)

    def list_tags(self, current_user: User) -> list[TagResponse]:
        return [TagResponse.model_validate(tag) for tag in self.repository.list_by_user(current_user.id)]

    def update_tag(self, current_user: User, tag_id: int, payload: TagUpdate) -> TagResponse:
        tag = self._ensure_tag_access(current_user, self.repository.get_by_id(tag_id))
        data = payload.model_dump(exclude_unset=True)
        new_name = data.get("name")
        if new_name:
            data["name"] = new_name.strip()
        if data.get("name") and data["name"] != tag.name:
            existing = self.repository.get_by_name(current_user.id, data["name"])
            if existing is not None and existing.id != tag.id:
                raise BusinessException("Tag name already exists.", status_code=status.HTTP_400_BAD_REQUEST)
        if data.get("color"):
            data["color"] = data["color"].strip()
        updated = self.repository.update(tag, **data)
        invalidate_dashboard_cache(updated.user_id)
        return TagResponse.model_validate(updated)

    def delete_tag(self, current_user: User, tag_id: int) -> None:
        tag = self._ensure_tag_access(current_user, self.repository.get_by_id(tag_id))
        self.repository.delete(tag)
        invalidate_dashboard_cache(tag.user_id)

    def attach_tags_to_item(self, current_user: User, item_id: int, tag_ids: list[int]) -> list[TagResponse]:
        item = self._ensure_item_access(current_user, self.item_repository.get_by_id(item_id))
        attached: list[TagResponse] = []
        for tag_id in tag_ids:
            tag = self._ensure_tag_access(current_user, self.repository.get_by_id(tag_id))
            existing_link = self.repository.get_item_tag_link(item.id, tag.id)
            if existing_link is None:
                try:
                    self.repository.create_item_tag_link(ItemTag(item_id=item.id, tag_id=tag.id))
                except IntegrityError:
                    self.db.rollback()
            attached.append(TagResponse.model_validate(tag))
        invalidate_dashboard_cache(item.user_id)
        return attached

    def detach_tag_from_item(self, current_user: User, item_id: int, tag_id: int) -> None:
        item = self._ensure_item_access(current_user, self.item_repository.get_by_id(item_id))
        tag = self._ensure_tag_access(current_user, self.repository.get_by_id(tag_id))
        link = self.repository.get_item_tag_link(item.id, tag.id)
        if link is None:
            raise BusinessException("Tag binding not found.", status_code=status.HTTP_404_NOT_FOUND)
        self.repository.delete_item_tag_link(link)
        invalidate_dashboard_cache(item.user_id)

    def sync_ai_tags(self, item: InboxItem, tags: list[str]) -> list[TagResponse]:
        normalized = [tag.strip() for tag in tags if tag and tag.strip()]
        synced: list[TagResponse] = []
        for tag_name in normalized:
            tag = self.repository.get_by_name(item.user_id, tag_name)
            if tag is None:
                tag = self.repository.create(Tag(user_id=item.user_id, name=tag_name, color="#409EFF"))
            if self.repository.get_item_tag_link(item.id, tag.id) is None:
                try:
                    self.repository.create_item_tag_link(ItemTag(item_id=item.id, tag_id=tag.id))
                except IntegrityError:
                    self.db.rollback()
            synced.append(TagResponse.model_validate(tag))
        if normalized:
            invalidate_dashboard_cache(item.user_id)
        return synced

    def get_tag_statistics(self, current_user: User) -> list[TagStatisticResponse]:
        stats = self.repository.get_tag_statistics(current_user.id)
        return [
            TagStatisticResponse(id=tag.id, name=tag.name, color=tag.color, item_count=item_count)
            for tag, item_count in stats
        ]

    def get_item_tags(self, item_id: int) -> list[TagResponse]:
        return [TagResponse.model_validate(tag) for tag in self.repository.list_tags_for_item(item_id)]

    def _ensure_tag_access(self, current_user: User, tag: Tag | None) -> Tag:
        if tag is None or tag.user_id != current_user.id:
            raise BusinessException("Tag not found.", status_code=status.HTTP_404_NOT_FOUND)
        return tag

    def _ensure_item_access(self, current_user: User, item: InboxItem | None) -> InboxItem:
        if item is None:
            raise BusinessException("Inbox item not found.", status_code=status.HTTP_404_NOT_FOUND)
        if current_user.role != "admin" and item.user_id != current_user.id:
            raise BusinessException("Inbox item not found.", status_code=status.HTTP_404_NOT_FOUND)
        return item
