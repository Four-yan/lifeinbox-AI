from fastapi import status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import BusinessException
from app.core.security import create_access_token, get_password_hash, verify_password
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.auth import TokenResponse, UserLogin
from app.schemas.user import CurrentUserResponse, UserCreate, UserResponse


class AuthService:
    def __init__(self, db: Session):
        self.db = db
        self.settings = get_settings()
        self.user_repository = UserRepository(db)

    def register(self, payload: UserCreate) -> UserResponse:
        existing_user = self.user_repository.get_by_email(payload.email)
        if existing_user:
            raise BusinessException("Email already registered.", status_code=status.HTTP_409_CONFLICT)

        user = self.user_repository.create_user(
            email=payload.email,
            username=payload.username,
            hashed_password=get_password_hash(payload.password),
        )
        return UserResponse.model_validate(user)

    def login(self, payload: UserLogin) -> TokenResponse:
        user = self.user_repository.get_by_email(payload.email)
        if user is None:
            raise BusinessException("User not found.", status_code=status.HTTP_404_NOT_FOUND)
        if not user.is_active:
            raise BusinessException("User is disabled.", status_code=status.HTTP_403_FORBIDDEN)
        if not verify_password(payload.password, user.hashed_password):
            raise BusinessException("Incorrect password.", status_code=status.HTTP_401_UNAUTHORIZED)

        return TokenResponse(
            access_token=create_access_token(str(user.id)),
            expires_in=self.settings.access_token_expire_minutes * 60,
        )

    def get_current_user_info(self, user: User) -> CurrentUserResponse:
        return CurrentUserResponse.model_validate(user)
