from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.ai_job import AIJob


class AIJobRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, job: AIJob) -> AIJob:
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        return job

    def get_by_id(self, job_id: int) -> AIJob | None:
        return self.db.get(AIJob, job_id)

    def list_jobs(
        self,
        *,
        user_id: int | None = None,
        item_id: int | None = None,
        status: str | None = None,
    ) -> list[AIJob]:
        stmt = select(AIJob)
        if user_id is not None:
            stmt = stmt.where(AIJob.user_id == user_id)
        if item_id is not None:
            stmt = stmt.where(AIJob.item_id == item_id)
        if status is not None:
            stmt = stmt.where(AIJob.status == status)
        stmt = stmt.order_by(AIJob.created_at.desc(), AIJob.id.desc())
        return list(self.db.scalars(stmt))

    def update(self, job: AIJob, **fields) -> AIJob:
        for field, value in fields.items():
            setattr(job, field, value)
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        return job
