from collections.abc import Generator

from fastapi import Depends, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.core.exceptions import BusinessException
from app.repositories.user_repository import UserRepository
from app.core.security import decode_access_token
from app.models.user import User

bearer_scheme = HTTPBearer(auto_error=False)


def get_db_session() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db_session),
) -> User:
    if credentials is None:
        raise BusinessException("Authentication required.", status_code=status.HTTP_401_UNAUTHORIZED)

    payload = decode_access_token(credentials.credentials)
    user = UserRepository(db).get_by_id(int(payload["sub"]))
    if user is None:
        raise BusinessException("User not found.", status_code=status.HTTP_404_NOT_FOUND)
    if not user.is_active:
        raise BusinessException("User is disabled.", status_code=status.HTTP_403_FORBIDDEN)
    return user
