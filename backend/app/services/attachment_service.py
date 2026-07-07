from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import BusinessException
from app.models.inbox_attachment import InboxAttachment
from app.models.user import User
from app.repositories.attachment_repository import AttachmentRepository
from app.repositories.inbox_item_repository import InboxItemRepository
from app.schemas.attachment import InboxAttachmentResponse


class AttachmentService:
    ALLOWED_EXTENSIONS = {"pdf", "png", "jpg", "jpeg", "txt"}
    MAX_FILE_SIZE = 10 * 1024 * 1024

    def __init__(self, db: Session):
        self.db = db
        self.settings = get_settings()
        self.attachment_repository = AttachmentRepository(db)
        self.inbox_repository = InboxItemRepository(db)

    def upload_attachment(self, current_user: User, item_id: int, file: UploadFile) -> InboxAttachmentResponse:
        item = self.inbox_repository.get_by_id(item_id)
        self._ensure_item_access(current_user, item.user_id if item else None, allow_admin=False)
        file_bytes, extension = self.validate_file(file)

        user_dir = self.settings.upload_path / str(current_user.id) / str(item_id)
        user_dir.mkdir(parents=True, exist_ok=True)

        stored_filename = f"{uuid4().hex}.{extension}"
        relative_file_path = Path("uploads") / str(current_user.id) / str(item_id) / stored_filename
        absolute_file_path = user_dir / stored_filename

        try:
            absolute_file_path.write_bytes(file_bytes)
        except OSError as exc:
            raise BusinessException("Failed to save file.", status_code=status.HTTP_500_INTERNAL_SERVER_ERROR) from exc

        attachment = InboxAttachment(
            item_id=item_id,
            user_id=current_user.id,
            original_filename=file.filename or stored_filename,
            stored_filename=stored_filename,
            file_path=relative_file_path.as_posix(),
            file_type=extension,
            mime_type=file.content_type or "application/octet-stream",
            file_size=len(file_bytes),
            parse_status="pending",
            extracted_text=None,
        )
        created = self.attachment_repository.create(attachment)
        return InboxAttachmentResponse.model_validate(created)

    def list_item_attachments(self, current_user: User, item_id: int) -> list[InboxAttachmentResponse]:
        item = self.inbox_repository.get_by_id(item_id)
        self._ensure_item_access(current_user, item.user_id if item else None, allow_admin=True)
        attachments = self.attachment_repository.list_by_item(item_id)
        return [InboxAttachmentResponse.model_validate(attachment) for attachment in attachments]

    def get_attachment(self, current_user: User, attachment_id: int) -> InboxAttachmentResponse:
        attachment = self.attachment_repository.get_by_id(attachment_id)
        if attachment is None:
            raise BusinessException("Attachment not found.", status_code=status.HTTP_404_NOT_FOUND)
        self._ensure_attachment_access(current_user, attachment.user_id)
        return InboxAttachmentResponse.model_validate(attachment)

    def delete_attachment(self, current_user: User, attachment_id: int) -> None:
        attachment = self.attachment_repository.get_by_id(attachment_id)
        if attachment is None:
            raise BusinessException("Attachment not found.", status_code=status.HTTP_404_NOT_FOUND)
        self._ensure_attachment_access(current_user, attachment.user_id)

        absolute_path = self.settings.upload_path.parent / attachment.file_path
        if absolute_path.exists():
            absolute_path.unlink()

        self.attachment_repository.delete(attachment)

    def validate_file(self, file: UploadFile) -> tuple[bytes, str]:
        if file.filename is None or not file.filename.strip():
            raise BusinessException("File is empty.", status_code=status.HTTP_400_BAD_REQUEST)

        extension = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
        if extension not in self.ALLOWED_EXTENSIONS:
            raise BusinessException("File type is not supported.", status_code=status.HTTP_400_BAD_REQUEST)

        file_bytes = file.file.read()
        if not file_bytes:
            raise BusinessException("File is empty.", status_code=status.HTTP_400_BAD_REQUEST)
        if len(file_bytes) > self.MAX_FILE_SIZE:
            raise BusinessException("File exceeds the 10MB size limit.", status_code=status.HTTP_400_BAD_REQUEST)
        return file_bytes, extension

    def _ensure_item_access(self, current_user: User, owner_user_id: int | None, *, allow_admin: bool) -> None:
        if owner_user_id is None:
            raise BusinessException("Inbox item not found.", status_code=status.HTTP_404_NOT_FOUND)
        if allow_admin and current_user.role == "admin":
            return
        if owner_user_id != current_user.id:
            raise BusinessException("No permission to access this inbox item.", status_code=status.HTTP_403_FORBIDDEN)

    def _ensure_attachment_access(self, current_user: User, owner_user_id: int) -> None:
        if current_user.role != "admin" and owner_user_id != current_user.id:
            raise BusinessException("Attachment not found.", status_code=status.HTTP_404_NOT_FOUND)
