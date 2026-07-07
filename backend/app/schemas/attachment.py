from datetime import datetime

from pydantic import BaseModel


class InboxAttachmentResponse(BaseModel):
    id: int
    item_id: int
    user_id: int
    original_filename: str
    stored_filename: str
    file_path: str
    file_type: str
    mime_type: str
    file_size: int
    parse_status: str
    extracted_text: str | None
    created_at: datetime | None

    model_config = {"from_attributes": True}
