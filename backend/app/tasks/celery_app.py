from celery import Celery

from app.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "lifeinbox_ai",
    broker=settings.redis_url,
    backend=settings.redis_url,
)
celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="Asia/Shanghai",
    enable_utc=False,
    task_track_started=True,
    task_always_eager=settings.task_always_eager or settings.app_env == "test",
    task_eager_propagates=True,
    beat_schedule={
        "scan-expired-reminders-daily": {
            "task": "scan_reminders_task",
            "schedule": 60 * 60 * 24,
        }
    },
)
celery_app.autodiscover_tasks(["app.tasks"])
