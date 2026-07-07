from __future__ import annotations

from datetime import datetime

from app.core.database import SessionLocal
from app.services.ai_analysis_service import AIAnalysisService
from app.services.ai_job_service import AIJobService
from app.services.reminder_service import ReminderService
from app.services.search_service import SearchService
from app.tasks.celery_app import celery_app


@celery_app.task(name="analyze_inbox_item_task")
def analyze_inbox_item_task(job_id: int) -> dict[str, str | int]:
    db = SessionLocal()
    try:
        job_service = AIJobService(db)
        job_service.mark_running(job_id)
        job = job_service.get_job_record(job_id)
        AIAnalysisService(db).analyze_item_by_system(job.item_id)
        job_service.mark_success(job_id)
        return {"job_id": job_id, "status": "success"}
    except Exception as exc:
        db.rollback()
        AIJobService(db).mark_failed(job_id, str(exc))
        raise
    finally:
        db.close()


@celery_app.task(name="generate_embedding_task")
def generate_embedding_task(job_id: int) -> dict[str, str | int]:
    db = SessionLocal()
    try:
        job_service = AIJobService(db)
        job_service.mark_running(job_id)
        job = job_service.get_job_record(job_id)
        SearchService(db).index_inbox_item(job.item_id)
        job_service.mark_success(job_id)
        return {"job_id": job_id, "status": "success"}
    except Exception as exc:
        db.rollback()
        AIJobService(db).mark_failed(job_id, str(exc))
        raise
    finally:
        db.close()


@celery_app.task(name="scan_reminders_task")
def scan_reminders_task(job_id: int | None = None) -> dict[str, str | int]:
    db = SessionLocal()
    try:
        if job_id is not None:
            job_service = AIJobService(db)
            job_service.mark_running(job_id)
            job_service.get_job_record(job_id)
        updated = ReminderService(db).scan_expired_reminders()
        if job_id is not None:
            AIJobService(db).mark_success(job_id)
        return {"job_id": job_id or 0, "status": "success", "updated": updated}
    except Exception as exc:
        db.rollback()
        if job_id is not None:
            AIJobService(db).mark_failed(job_id, str(exc))
        raise
    finally:
        db.close()
