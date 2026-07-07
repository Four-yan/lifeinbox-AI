from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.inbox_ai_result import InboxAIResult


class InboxAIResultRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, result: InboxAIResult) -> InboxAIResult:
        self.db.add(result)
        self.db.commit()
        self.db.refresh(result)
        return result

    def get_latest_by_item_id(self, item_id: int) -> InboxAIResult | None:
        stmt = (
            select(InboxAIResult)
            .where(InboxAIResult.item_id == item_id)
            .order_by(InboxAIResult.created_at.desc(), InboxAIResult.id.desc())
        )
        return self.db.scalar(stmt)
