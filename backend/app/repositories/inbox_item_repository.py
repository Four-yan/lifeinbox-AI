from sqlalchemy import distinct, func, or_, select
from sqlalchemy.orm import Session

from app.models.inbox_item import InboxItem
from app.models.item_tag import ItemTag
from app.schemas.inbox_item import InboxItemListQuery, InboxItemUpdate


class InboxItemRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, item: InboxItem) -> InboxItem:
        self.db.add(item)
        self.db.commit()
        self.db.refresh(item)
        return item

    def get_by_id(self, item_id: int) -> InboxItem | None:
        return self.db.get(InboxItem, item_id)

    def list_by_user(self, user_id: int | None, query: InboxItemListQuery) -> tuple[list[InboxItem], int]:
        stmt = select(InboxItem)
        count_stmt = select(func.count(InboxItem.id))

        if user_id is not None:
            stmt = stmt.where(InboxItem.user_id == user_id)
            count_stmt = count_stmt.where(InboxItem.user_id == user_id)

        if query.keyword:
            keyword = f"%{query.keyword}%"
            keyword_filter = or_(InboxItem.title.ilike(keyword), InboxItem.raw_content.ilike(keyword))
            stmt = stmt.where(keyword_filter)
            count_stmt = count_stmt.where(keyword_filter)

        if query.item_type:
            stmt = stmt.where(InboxItem.item_type == query.item_type)
            count_stmt = count_stmt.where(InboxItem.item_type == query.item_type)

        if query.status:
            stmt = stmt.where(InboxItem.status == query.status)
            count_stmt = count_stmt.where(InboxItem.status == query.status)

        if query.priority:
            stmt = stmt.where(InboxItem.priority == query.priority)
            count_stmt = count_stmt.where(InboxItem.priority == query.priority)

        if query.tag_id:
            stmt = stmt.join(ItemTag, ItemTag.item_id == InboxItem.id).where(ItemTag.tag_id == query.tag_id)
            count_stmt = count_stmt.join(ItemTag, ItemTag.item_id == InboxItem.id).where(ItemTag.tag_id == query.tag_id)

        if query.start_date:
            stmt = stmt.where(InboxItem.created_at >= query.start_date)
            count_stmt = count_stmt.where(InboxItem.created_at >= query.start_date)

        if query.end_date:
            stmt = stmt.where(InboxItem.created_at <= query.end_date)
            count_stmt = count_stmt.where(InboxItem.created_at <= query.end_date)

        total_stmt = count_stmt.with_only_columns(func.count(distinct(InboxItem.id))) if query.tag_id else count_stmt
        total = self.db.scalar(total_stmt) or 0
        offset = (query.page - 1) * query.page_size
        if query.tag_id:
            stmt = stmt.distinct()
        items = list(
            self.db.scalars(
                stmt.order_by(InboxItem.created_at.desc()).offset(offset).limit(query.page_size)
            )
        )
        return items, total

    def update(self, item: InboxItem, payload: InboxItemUpdate) -> InboxItem:
        for field, value in payload.model_dump(exclude_unset=True).items():
            setattr(item, field, value)
        self.db.add(item)
        self.db.commit()
        self.db.refresh(item)
        return item

    def delete(self, item: InboxItem) -> None:
        self.db.delete(item)
        self.db.commit()

    def search(self, user_id: int | None, keyword: str) -> list[InboxItem]:
        query = InboxItemListQuery(keyword=keyword)
        items, _ = self.list_by_user(user_id, query)
        return items

    def count_by_type(self, user_id: int | None = None) -> dict[str, int]:
        stmt = select(InboxItem.item_type, func.count(InboxItem.id)).group_by(InboxItem.item_type)
        if user_id is not None:
            stmt = stmt.where(InboxItem.user_id == user_id)
        return {item_type or "unknown": count for item_type, count in self.db.execute(stmt).all()}

    def count_by_status(self, user_id: int | None = None) -> dict[str, int]:
        stmt = select(InboxItem.status, func.count(InboxItem.id)).group_by(InboxItem.status)
        if user_id is not None:
            stmt = stmt.where(InboxItem.user_id == user_id)
        return {status: count for status, count in self.db.execute(stmt).all()}
