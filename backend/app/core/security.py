from datetime import datetime, timedelta, timezone

from passlib.hash import bcrypt_sha256
import jwt
from jwt import ExpiredSignatureError, InvalidTokenError

from app.core.exceptions import BusinessException
from app.core.config import get_settings

def get_password_hash(password: str) -> str:
    return bcrypt_sha256.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt_sha256.verify(plain_password, hashed_password)


def create_access_token(subject: str) -> str:
    settings = get_settings()
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_expire_minutes)
    payload = {"sub": subject, "exp": expires_at}
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict:
    settings = get_settings()
    try:
        return jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
    except ExpiredSignatureError as exc:
        raise BusinessException("Token has expired.", status_code=401) from exc
    except InvalidTokenError as exc:
        raise BusinessException("Token is invalid.", status_code=401) from exc


def hash_password(password: str) -> str:
    return get_password_hash(password)
