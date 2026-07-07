from fastapi import APIRouter, Depends, File, UploadFile, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, get_db_session
from app.models.user import User
from app.schemas.attachment import InboxAttachmentResponse
from app.schemas.common import ApiResponse
from app.services.attachment_service import AttachmentService

router = APIRouter()


@router.post(
    "/inbox/items/{item_id}/attachments",
    response_model=ApiResponse[InboxAttachmentResponse],
    status_code=status.HTTP_201_CREATED,
)
def upload_attachment(
    item_id: int,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    attachment = AttachmentService(db).upload_attachment(current_user, item_id, file)
    return ApiResponse(message="Attachment uploaded successfully.", data=attachment)


@router.get("/inbox/items/{item_id}/attachments", response_model=ApiResponse[list[InboxAttachmentResponse]])
def list_item_attachments(
    item_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    attachments = AttachmentService(db).list_item_attachments(current_user, item_id)
    return ApiResponse(message="Attachments fetched successfully.", data=attachments)


@router.get("/attachments/{attachment_id}", response_model=ApiResponse[InboxAttachmentResponse])
def get_attachment(
    attachment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    attachment = AttachmentService(db).get_attachment(current_user, attachment_id)
    return ApiResponse(message="Attachment fetched successfully.", data=attachment)


@router.delete("/attachments/{attachment_id}", response_model=ApiResponse[dict])
def delete_attachment(
    attachment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    AttachmentService(db).delete_attachment(current_user, attachment_id)
    return ApiResponse(message="Attachment deleted successfully.", data={"id": attachment_id})
