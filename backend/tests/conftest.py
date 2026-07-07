import os
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool


@pytest.fixture()
def client(tmp_path) -> Generator[TestClient, None, None]:
    os.environ["APP_ENV"] = "test"
    os.environ["DATABASE_URL"] = "sqlite+pysqlite:///:memory:"
    os.environ["JWT_SECRET_KEY"] = "test-secret"
    os.environ["REDIS_URL"] = "redis://localhost:6379/1"
    os.environ["UPLOAD_DIR"] = str(tmp_path / "uploads")
    os.environ["LLM_PROVIDER"] = "deepseek"
    os.environ["EMBEDDING_PROVIDER"] = "mock"
    os.environ["TASK_ALWAYS_EAGER"] = "true"
    os.environ["ASYNC_TASKS_ENABLED"] = "false"

    from app.api.dependencies import get_db_session
    from app.core.config import get_settings
    from app.core.database import Base
    from app.main import create_app
    from app.models.user import User

    get_settings.cache_clear()

    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        future=True,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    testing_session_local = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine,
        future=True,
    )
    Base.metadata.create_all(bind=engine)

    def override_get_db_session():
        db = testing_session_local()
        try:
            yield db
        finally:
            db.close()

    app = create_app()
    app.state.testing_session_local = testing_session_local
    app.state.user_model = User
    app.dependency_overrides[get_db_session] = override_get_db_session

    with TestClient(app) as test_client:
        yield test_client

    get_settings.cache_clear()


@pytest.fixture()
def db_session(client) -> Generator[Session, None, None]:
    db = client.app.state.testing_session_local()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture()
def create_user(client):
    def _create_user(*, email: str, username: str, password: str = "StrongPass123") -> dict:
        response = client.post(
            "/api/v1/auth/register",
            json={
                "email": email,
                "username": username,
                "password": password,
            },
        )
        assert response.status_code == 201
        return response.json()["data"]

    return _create_user


@pytest.fixture()
def login_user(client):
    def _login_user(*, email: str, password: str = "StrongPass123") -> dict[str, str]:
        response = client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": password},
        )
        assert response.status_code == 200
        token = response.json()["data"]["access_token"]
        return {"Authorization": f"Bearer {token}"}

    return _login_user


@pytest.fixture()
def auth_headers_factory(create_user, login_user):
    def _auth_headers_factory(*, email: str, username: str, password: str = "StrongPass123") -> tuple[dict, dict[str, str]]:
        user = create_user(email=email, username=username, password=password)
        headers = login_user(email=email, password=password)
        return user, headers

    return _auth_headers_factory


@pytest.fixture()
def test_user(auth_headers_factory) -> dict:
    user, _ = auth_headers_factory(email="fixture-user@example.com", username="fixture_user")
    return user


@pytest.fixture()
def test_headers(auth_headers_factory) -> dict[str, str]:
    _, headers = auth_headers_factory(email="fixture-auth@example.com", username="fixture_auth")
    return headers


@pytest.fixture()
def test_token(client, create_user):
    create_user(email="fixture-token@example.com", username="fixture_token")
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "fixture-token@example.com", "password": "StrongPass123"},
    )
    assert response.status_code == 200
    return response.json()["data"]["access_token"]
