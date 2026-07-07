from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, get_db_session
from app.models.user import User
from app.schemas.common import ApiResponse
from app.schemas.tag import ItemTagAttachRequest, TagCreate, TagResponse, TagStatisticResponse, TagUpdate
from app.services.tag_service import TagService

router = APIRouter()
item_tag_router = APIRouter()


@router.post("", response_model=ApiResponse[TagResponse], status_code=status.HTTP_201_CREATED)
def create_tag(
    payload: TagCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    tag = TagService(db).create_tag(current_user, payload)
    return ApiResponse(message="Tag created successfully.", data=tag)


@router.get("", response_model=ApiResponse[list[TagResponse]])
def list_tags(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    tags = TagService(db).list_tags(current_user)
    return ApiResponse(message="Tags fetched successfully.", data=tags)


@router.get("/statistics", response_model=ApiResponse[list[TagStatisticResponse]])
def get_tag_statistics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    stats = TagService(db).get_tag_statistics(current_user)
    return ApiResponse(message="Tag statistics fetched successfully.", data=stats)


@router.put("/{tag_id}", response_model=ApiResponse[TagResponse])
def update_tag(
    tag_id: int,
    payload: TagUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    tag = TagService(db).update_tag(current_user, tag_id, payload)
    return ApiResponse(message="Tag updated successfully.", data=tag)


@router.delete("/{tag_id}", response_model=ApiResponse[dict])
def delete_tag(
    tag_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    TagService(db).delete_tag(current_user, tag_id)
    return ApiResponse(message="Tag deleted successfully.", data={"id": tag_id})


@item_tag_router.post("/{item_id}/tags", response_model=ApiResponse[list[TagResponse]])
def attach_tags_to_item(
    item_id: int,
    payload: ItemTagAttachRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    tags = TagService(db).attach_tags_to_item(current_user, item_id, payload.tag_ids)
    return ApiResponse(message="Tags attached successfully.", data=tags)


@item_tag_router.delete("/{item_id}/tags/{tag_id}", response_model=ApiResponse[dict])
def detach_tag_from_item(
    item_id: int,
    tag_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    TagService(db).detach_tag_from_item(current_user, item_id, tag_id)
    return ApiResponse(message="Tag detached successfully.", data={"item_id": item_id, "tag_id": tag_id})
