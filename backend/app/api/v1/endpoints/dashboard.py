from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, get_db_session
from app.models.user import User
from app.schemas.common import ApiResponse
from app.schemas.dashboard import DashboardOverviewResponse
from app.services.dashboard_service import DashboardService

router = APIRouter()


@router.get("/overview", response_model=ApiResponse[DashboardOverviewResponse])
def get_dashboard_overview(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    payload = DashboardService(db).get_overview(current_user)
    return ApiResponse(message="Dashboard overview fetched successfully.", data=payload)
