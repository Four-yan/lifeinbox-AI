from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, get_db_session
from app.core.config import get_settings
from app.core.exceptions import BusinessException
from app.models.user import User
from app.schemas.ai_analysis import AIAnalysisResponse
from app.schemas.ai_job import AIJobResponse
from app.schemas.common import ApiResponse
from app.services.ai_analysis_service import AIAnalysisService
from app.services.ai_job_service import AIJobService
from app.services.inbox_service import InboxService
from app.tasks.ai_tasks import analyze_inbox_item_task

router = APIRouter()


@router.post("/items/{item_id}/analyze", response_model=ApiResponse[AIAnalysisResponse])
def analyze_inbox_item(
    item_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    result = AIAnalysisService(db).analyze_inbox_item(current_user, item_id)
    return ApiResponse(message="Inbox item analyzed successfully.", data=result)


@router.get("/items/{item_id}/result", response_model=ApiResponse[AIAnalysisResponse])
def get_ai_analysis_result(
    item_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    result = AIAnalysisService(db).get_latest_result(current_user, item_id)
    return ApiResponse(message="AI analysis result fetched successfully.", data=result)


@router.post("/items/{item_id}/analyze-async", response_model=ApiResponse[AIJobResponse], status_code=status.HTTP_202_ACCEPTED)
def analyze_inbox_item_async(
    item_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    settings = get_settings()
    if not settings.async_tasks_enabled:
        raise BusinessException(
            "Async AI analysis is disabled in the current environment. Enable Redis/Celery or use the synchronous analyze endpoint.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    InboxService(db).get_item_detail(current_user, item_id)
    job_service = AIJobService(db)
    job = job_service.create_job(user_id=current_user.id, item_id=item_id, job_type="analyze")
    try:
        async_result = analyze_inbox_item_task.delay(job.id)
        updated_job = job_service.update_task_id(job.id, async_result.id)
    except Exception as exc:
        job_service.mark_failed(job.id, str(exc))
        raise BusinessException("Failed to enqueue AI analyze job.", status_code=status.HTTP_502_BAD_GATEWAY) from exc
    return ApiResponse(message="AI analyze job created successfully.", data=updated_job)


@router.get("/jobs/{job_id}", response_model=ApiResponse[AIJobResponse])
def get_ai_job(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    job = AIJobService(db).get_job(current_user, job_id)
    return ApiResponse(message="AI job fetched successfully.", data=job)


@router.get("/jobs", response_model=ApiResponse[list[AIJobResponse]])
def list_ai_jobs(
    item_id: int | None = Query(default=None),
    job_status: str | None = Query(default=None, alias="status"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    jobs = AIJobService(db).list_jobs(current_user, item_id=item_id, status=job_status)
    return ApiResponse(message="AI jobs fetched successfully.", data=jobs)
