from __future__ import annotations

from datetime import datetime

from fastapi import status
from sqlalchemy.orm import Session

from app.core.exceptions import BusinessException
from app.models.ai_job import AIJob
from app.models.user import User
from app.repositories.ai_job_repository import AIJobRepository
from app.schemas.ai_job import AIJobResponse


class AIJobService:
    def __init__(self, db: Session):
        self.db = db
        self.repository = AIJobRepository(db)

    def create_job(self, *, user_id: int, item_id: int, job_type: str, task_id: str | None = None) -> AIJobResponse:
        job = AIJob(
            user_id=user_id,
            item_id=item_id,
            task_id=task_id,
            job_type=job_type,
            status="pending",
        )
        return AIJobResponse.model_validate(self.repository.create(job))

    def get_job(self, current_user: User, job_id: int) -> AIJobResponse:
        job = self.repository.get_by_id(job_id)
        job = self._ensure_access(current_user, job)
        return AIJobResponse.model_validate(job)

    def list_jobs(
        self,
        current_user: User,
        *,
        item_id: int | None = None,
        status: str | None = None,
    ) -> list[AIJobResponse]:
        scoped_user_id = None if current_user.role == "admin" else current_user.id
        jobs = self.repository.list_jobs(user_id=scoped_user_id, item_id=item_id, status=status)
        return [AIJobResponse.model_validate(job) for job in jobs]

    def update_task_id(self, job_id: int, task_id: str) -> AIJobResponse:
        job = self._require_job(job_id)
        return AIJobResponse.model_validate(self.repository.update(job, task_id=task_id))

    def mark_running(self, job_id: int) -> AIJobResponse:
        job = self._require_job(job_id)
        return AIJobResponse.model_validate(
            self.repository.update(
                job,
                status="running",
                started_at=datetime.now(),
                error_message=None,
            )
        )

    def mark_success(self, job_id: int) -> AIJobResponse:
        job = self._require_job(job_id)
        return AIJobResponse.model_validate(
            self.repository.update(
                job,
                status="success",
                finished_at=datetime.now(),
                error_message=None,
            )
        )

    def mark_failed(self, job_id: int, error_message: str) -> AIJobResponse:
        job = self._require_job(job_id)
        finished_at = datetime.now()
        started_at = job.started_at or finished_at
        return AIJobResponse.model_validate(
            self.repository.update(
                job,
                status="failed",
                error_message=error_message[:2000],
                started_at=started_at,
                finished_at=finished_at,
            )
        )

    def get_job_record(self, job_id: int) -> AIJob:
        return self._require_job(job_id)

    def _require_job(self, job_id: int) -> AIJob:
        job = self.repository.get_by_id(job_id)
        if job is None:
            raise BusinessException("AI job not found.", status_code=status.HTTP_404_NOT_FOUND)
        return job

    def _ensure_access(self, current_user: User, job: AIJob | None) -> AIJob:
        if job is None:
            raise BusinessException("AI job not found.", status_code=status.HTTP_404_NOT_FOUND)
        if current_user.role != "admin" and job.user_id != current_user.id:
            raise BusinessException("AI job not found.", status_code=status.HTTP_404_NOT_FOUND)
        return job
