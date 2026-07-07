# Compatibility shim: the canonical Celery app lives in app.tasks.celery_app.
# Keep this re-export to avoid breaking older imports while using a single
# runtime entrypoint across Docker, CLI commands, and docs.
from app.tasks.celery_app import celery_app

__all__ = ["celery_app"]
