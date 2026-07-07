from fastapi import APIRouter

from app.api.v1.endpoints.ai_analysis import router as ai_router
from app.api.v1.endpoints.attachments import router as attachment_router
from app.api.v1.endpoints.auth import router as auth_router
from app.api.v1.endpoints.dashboard import router as dashboard_router
from app.api.v1.endpoints.health import router as health_router
from app.api.v1.endpoints.inbox_items import router as inbox_router
from app.api.v1.endpoints.reminders import router as reminder_router
from app.api.v1.endpoints.search import router as search_router
from app.api.v1.endpoints.tags import item_tag_router, router as tag_router

router = APIRouter()
router.include_router(health_router, tags=["health"])
router.include_router(auth_router, prefix="/auth", tags=["auth"])
router.include_router(inbox_router, prefix="/inbox/items", tags=["inbox-items"])
router.include_router(item_tag_router, prefix="/inbox/items", tags=["item-tags"])
router.include_router(inbox_router, prefix="/inbox-items", tags=["inbox-items-legacy"])
router.include_router(attachment_router, tags=["attachments"])
router.include_router(ai_router, prefix="/ai", tags=["ai-analysis"])
router.include_router(dashboard_router, prefix="/dashboard", tags=["dashboard"])
router.include_router(reminder_router, prefix="/reminders", tags=["reminders"])
router.include_router(search_router, prefix="/search", tags=["search"])
router.include_router(tag_router, prefix="/tags", tags=["tags"])
