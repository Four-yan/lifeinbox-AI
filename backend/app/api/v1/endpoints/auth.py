from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, get_db_session
from app.models.user import User
from app.schemas.auth import TokenResponse, UserLogin
from app.schemas.common import ApiResponse
from app.schemas.user import CurrentUserResponse, UserCreate, UserResponse
from app.services.auth_service import AuthService

router = APIRouter()


@router.post("/register", response_model=ApiResponse[UserResponse], status_code=status.HTTP_201_CREATED)
def register_user(payload: UserCreate, db: Session = Depends(get_db_session)):
    user = AuthService(db).register(payload)
    return ApiResponse(message="User registered successfully.", data=user)


@router.post("/login", response_model=ApiResponse[TokenResponse])
def login_user(payload: UserLogin, db: Session = Depends(get_db_session)):
    token = AuthService(db).login(payload)
    return ApiResponse(message="Login successful.", data=token)


@router.get("/me", response_model=ApiResponse[CurrentUserResponse])
def get_me(current_user: User = Depends(get_current_user), db: Session = Depends(get_db_session)):
    user_info = AuthService(db).get_current_user_info(current_user)
    return ApiResponse(message="Current user fetched successfully.", data=user_info)
