from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class InboxItem(Base):
    __tablename__ = "inbox_items"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    title: Mapped[str] = mapped_column(String(255), index=True)
    raw_content: Mapped[str] = mapped_column(Text)
    source_type: Mapped[str] = mapped_column(String(50), index=True)
    item_type: Mapped[str | None] = mapped_column(String(50), nullable=True, index=True)
    status: Mapped[str] = mapped_column(String(50), default="processing", server_default="processing", index=True)
    priority: Mapped[str] = mapped_column(String(20), default="medium", server_default="medium", index=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    occurred_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )

    user = relationship("User", back_populates="inbox_items")
    reminders = relationship("Reminder", back_populates="item", cascade="all, delete-orphan")
    attachments = relationship("InboxAttachment", back_populates="item", cascade="all, delete-orphan")
    ai_results = relationship("InboxAIResult", back_populates="item", cascade="all, delete-orphan")
    ai_jobs = relationship("AIJob", back_populates="item", cascade="all, delete-orphan")
    tag_links = relationship("ItemTag", back_populates="item", cascade="all, delete-orphan")
