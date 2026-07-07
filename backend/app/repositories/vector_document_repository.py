from __future__ import annotations

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.vector_document import VectorDocument


class VectorDocumentRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, document: VectorDocument) -> VectorDocument:
        self.db.add(document)
        self.db.commit()
        self.db.refresh(document)
        return document

    def list_by_user(self, user_id: int) -> list[VectorDocument]:
        stmt = select(VectorDocument).where(VectorDocument.user_id == user_id).order_by(VectorDocument.created_at.asc())
        return list(self.db.scalars(stmt))

    def list_by_item_id(self, item_id: int) -> list[VectorDocument]:
        stmt = select(VectorDocument).where(VectorDocument.item_id == item_id).order_by(VectorDocument.created_at.asc())
        return list(self.db.scalars(stmt))

    def delete_by_item_id(self, item_id: int) -> None:
        self.db.execute(delete(VectorDocument).where(VectorDocument.item_id == item_id))
        self.db.commit()

    def delete_by_user_id(self, user_id: int) -> None:
        self.db.execute(delete(VectorDocument).where(VectorDocument.user_id == user_id))
        self.db.commit()
