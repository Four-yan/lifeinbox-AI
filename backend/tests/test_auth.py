import warnings
from pathlib import Path

from app.core.security import create_access_token, decode_access_token
from app.models.user import User


def test_user_can_register_successfully(client):
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "user@example.com",
            "username": "testuser",
            "password": "StrongPass123",
        },
    )

    assert response.status_code == 201
    payload = response.json()
    assert payload["success"] is True
    assert payload["data"]["email"] == "user@example.com"
    assert payload["data"]["username"] == "testuser"


def test_register_rejects_duplicate_email(client, create_user):
    create_user(email="duplicate@example.com", username="duplicate_user")

    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "duplicate@example.com",
            "username": "duplicate_user",
            "password": "StrongPass123",
        },
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "Email already registered."


def test_user_can_login_successfully(client, create_user):
    create_user(email="login@example.com", username="login_user")

    response = client.post(
        "/api/v1/auth/login",
        json={"email": "login@example.com", "password": "StrongPass123"},
    )

    assert response.status_code == 200
    payload = response.json()["data"]
    assert payload["access_token"]
    assert payload["token_type"] == "bearer"
    assert payload["expires_in"] > 0


def test_login_rejects_invalid_password(client, create_user):
    create_user(email="wrongpass@example.com", username="wrongpass_user")

    response = client.post(
        "/api/v1/auth/login",
        json={"email": "wrongpass@example.com", "password": "bad-pass"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Incorrect password."


def test_unauthenticated_user_cannot_access_protected_endpoint(client):
    response = client.get("/api/v1/auth/me")

    assert response.status_code == 401


def test_authenticated_user_can_fetch_current_profile(client, auth_headers_factory):
    _, headers = auth_headers_factory(email="me@example.com", username="me_user")

    response = client.get("/api/v1/auth/me", headers=headers)

    assert response.status_code == 200
    payload = response.json()["data"]
    assert payload["email"] == "me@example.com"
    assert payload["role"] == "user"
    assert payload["is_active"] is True


def test_disabled_user_cannot_login(client, create_user, db_session):
    create_user(email="disabled@example.com", username="disabled_user")

    user = db_session.query(User).filter(User.email == "disabled@example.com").one()
    user.is_active = False
    db_session.add(user)
    db_session.commit()

    response = client.post(
        "/api/v1/auth/login",
        json={"email": "disabled@example.com", "password": "StrongPass123"},
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "User is disabled."


def test_jwt_token_roundtrip_emits_no_deprecation_warning():
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        token = create_access_token("42")
        payload = decode_access_token(token)

    assert payload["sub"] == "42"
    assert not [warning for warning in caught if issubclass(warning.category, DeprecationWarning)]


def test_local_and_docker_env_templates_are_split():
    backend_dir = Path(__file__).resolve().parents[1]
    local_env = (backend_dir / ".env.local.example").read_text(encoding="utf-8")
    docker_env = (backend_dir / ".env.docker.example").read_text(encoding="utf-8")

    assert "APP_DATABASE_URL=sqlite+pysqlite:///./lifeinbox.db" in local_env
    assert "APP_ASYNC_TASKS_ENABLED=false" in local_env
    assert "APP_DATABASE_URL=mysql+pymysql://lifeinbox:lifeinbox@mysql:3306/lifeinbox_ai" in docker_env
    assert "APP_REDIS_URL=redis://redis:6379/0" in docker_env
    assert "APP_ASYNC_TASKS_ENABLED=true" in docker_env
