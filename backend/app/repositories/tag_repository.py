from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.item_tag import ItemTag
from app.models.tag import Tag


class TagRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, tag: Tag) -> Tag:
        self.db.add(tag)
        self.db.commit()
        self.db.refresh(tag)
        return tag

    def get_by_id(self, tag_id: int) -> Tag | None:
        return self.db.get(Tag, tag_id)

    def get_by_name(self, user_id: int, name: str) -> Tag | None:
        stmt = select(Tag).where(Tag.user_id == user_id, Tag.name == name)
        return self.db.scalar(stmt)

    def list_by_user(self, user_id: int) -> list[Tag]:
        stmt = select(Tag).where(Tag.user_id == user_id).order_by(Tag.created_at.asc(), Tag.id.asc())
        return list(self.db.scalars(stmt))

    def update(self, tag: Tag, **fields) -> Tag:
        for field, value in fields.items():
            setattr(tag, field, value)
        self.db.add(tag)
        self.db.commit()
        self.db.refresh(tag)
        return tag

    def delete(self, tag: Tag) -> None:
        self.db.delete(tag)
        self.db.commit()

    def get_item_tag_link(self, item_id: int, tag_id: int) -> ItemTag | None:
        stmt = select(ItemTag).where(ItemTag.item_id == item_id, ItemTag.tag_id == tag_id)
        return self.db.scalar(stmt)

    def create_item_tag_link(self, link: ItemTag) -> ItemTag:
        self.db.add(link)
        self.db.commit()
        self.db.refresh(link)
        return link

    def delete_item_tag_link(self, link: ItemTag) -> None:
        self.db.delete(link)
        self.db.commit()

    def list_tags_for_item(self, item_id: int) -> list[Tag]:
        stmt = (
            select(Tag)
            .join(ItemTag, ItemTag.tag_id == Tag.id)
            .where(ItemTag.item_id == item_id)
            .order_by(Tag.created_at.asc(), Tag.id.asc())
        )
        return list(self.db.scalars(stmt))

    def get_tag_statistics(self, user_id: int) -> list[tuple[Tag, int]]:
        stmt = (
            select(Tag, func.count(ItemTag.id))
            .outerjoin(ItemTag, ItemTag.tag_id == Tag.id)
            .where(Tag.user_id == user_id)
            .group_by(Tag.id)
            .order_by(Tag.created_at.asc(), Tag.id.asc())
        )
        return list(self.db.execute(stmt).all())
