from app.core.database import SessionLocal
from app.services.inbox_service import InboxService
from app.tasks.celery_app import celery_app


@celery_app.task(name="process_inbox_item")
def process_inbox_item(item_id: int) -> None:
    db = SessionLocal()
    try:
        InboxService(db).process_item(item_id)
    finally:
        db.close()
