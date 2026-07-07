import os
from importlib import reload


def test_health_endpoint_returns_required_payload(client):
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "LifeInbox AI",
    }


def test_settings_support_requested_env_names(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "mysql+pymysql://demo:demo@localhost:3306/lifeinbox")
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/9")
    monkeypatch.setenv("JWT_SECRET_KEY", "super-secret")
    monkeypatch.setenv("JWT_ALGORITHM", "HS256")
    monkeypatch.setenv("ACCESS_TOKEN_EXPIRE_MINUTES", "90")
    monkeypatch.setenv("OPENAI_API_KEY", "openai-key")
    monkeypatch.setenv("DEEPSEEK_API_KEY", "deepseek-key")
    monkeypatch.setenv("QWEN_API_KEY", "qwen-key")
    monkeypatch.setenv("UPLOAD_DIR", "./uploads")

    import app.core.config as config_module

    reload(config_module)
    config_module.get_settings.cache_clear()
    settings = config_module.get_settings()

    assert settings.database_url == "mysql+pymysql://demo:demo@localhost:3306/lifeinbox"
    assert settings.redis_url == "redis://localhost:6379/9"
    assert settings.jwt_secret_key == "super-secret"
    assert settings.access_token_expire_minutes == 90
    assert settings.openai_api_key == "openai-key"
    assert settings.deepseek_api_key == "deepseek-key"
    assert settings.qwen_api_key == "qwen-key"
    assert settings.upload_dir == "./uploads"

    config_module.get_settings.cache_clear()


def test_backend_env_example_uses_requested_variable_names():
    env_path = os.path.join(os.path.dirname(__file__), "..", ".env.example")
    with open(env_path, encoding="utf-8") as env_file:
        env_text = env_file.read()

    assert "DATABASE_URL=" in env_text
    assert "REDIS_URL=" in env_text
    assert "JWT_SECRET_KEY=" in env_text
    assert "ACCESS_TOKEN_EXPIRE_MINUTES=" in env_text
    assert "UPLOAD_DIR=" in env_text
