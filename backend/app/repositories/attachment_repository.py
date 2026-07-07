from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.inbox_attachment import InboxAttachment


class AttachmentRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, attachment: InboxAttachment) -> InboxAttachment:
        self.db.add(attachment)
        self.db.commit()
        self.db.refresh(attachment)
        return attachment

    def get_by_id(self, attachment_id: int) -> InboxAttachment | None:
        return self.db.get(InboxAttachment, attachment_id)

    def list_by_item(self, item_id: int) -> list[InboxAttachment]:
        stmt = select(InboxAttachment).where(InboxAttachment.item_id == item_id).order_by(InboxAttachment.created_at.desc())
        return list(self.db.scalars(stmt))

    def delete(self, attachment: InboxAttachment) -> None:
        self.db.delete(attachment)
        self.db.commit()
