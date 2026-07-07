from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel

JobType = Literal["analyze", "embedding", "reminder_scan"]
JobStatus = Literal["pending", "running", "success", "failed"]


class AIJobResponse(BaseModel):
    id: int
    user_id: int
    item_id: int
    task_id: str | None
    job_type: JobType
    status: JobStatus
    error_message: str | None
    started_at: datetime | None
    finished_at: datetime | None
    created_at: datetime | None

    model_config = {"from_attributes": True}
