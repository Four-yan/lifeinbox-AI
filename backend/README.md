# LifeInbox AI Backend

This directory contains the FastAPI backend for LifeInbox AI.

## Compose Usage Matrix

There are two Compose entry points in this repository, and they are not meant for the same purpose:

| Scenario | Compose file | Starts | Recommended for |
| --- | --- | --- | --- |
| Backend-focused container development | [backend/docker-compose.yml](/C:/Users/20782/Documents/New%20project%202/backend/docker-compose.yml) | Backend, MySQL, Redis, Celery worker, Celery beat | Backend debugging and container verification |
| Full product demo | [docker-compose.yml](/C:/Users/20782/Documents/New%20project%202/docker-compose.yml) | Frontend, Nginx, backend, MySQL, Redis, Celery worker, Celery beat | End-to-end showcase and complete integration demo |

Rule of thumb:

- If you are working only on backend infrastructure, use `backend/docker-compose.yml`.
- If you want the real demo environment, do not use the backend Compose file. Use the root Compose file instead.

## Local Backend Startup

This is the fastest backend development path and uses SQLite by default.

```bash
cd backend
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
copy .env.local.example .env
alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

API endpoints:

- API: [http://localhost:8000/api/v1](http://localhost:8000/api/v1)
- Swagger: [http://localhost:8000/api/v1/docs](http://localhost:8000/api/v1/docs)

## Backend Container Development

Use this mode when you want MySQL, Redis, and Celery in containers but do not need the frontend demo shell.

```bash
cd backend
copy .env.docker.example .env
docker compose up -d
docker compose exec backend alembic upgrade head
docker compose logs -f backend
```

This starts:

- `backend`
- `mysql`
- `redis`
- `celery_worker`
- `celery_beat`

This does not start:

- `frontend`
- `nginx`

## Full Demo Environment

For interview demos, GitHub showcase walkthroughs, and complete end-to-end verification, go back to the repository root and use the root Compose file:

```bash
copy .env.example .env
docker compose build
docker compose up -d
docker compose exec backend alembic upgrade head
docker compose logs -f backend
```

Demo URLs:

- App: [http://localhost](http://localhost)
- Swagger: [http://localhost/api/v1/docs](http://localhost/api/v1/docs)

## Celery Entry

Use this Celery application path as the single backend startup reference:

```bash
app.tasks.celery_app:celery_app
```

Examples:

```bash
cd backend
celery -A app.tasks.celery_app:celery_app worker --loglevel=info
celery -A app.tasks.celery_app:celery_app beat --loglevel=info
```

## Environment Files

Use the following templates depending on the scenario:

- [backend/.env.local.example](/C:/Users/20782/Documents/New%20project%202/backend/.env.local.example): local SQLite development
- [backend/.env.docker.example](/C:/Users/20782/Documents/New%20project%202/backend/.env.docker.example): backend container development
- Root [.env.example](/C:/Users/20782/Documents/New%20project%202/.env.example): full demo environment

Recommended primary environment variable names:

- `DATABASE_URL`
- `REDIS_URL`
- `JWT_SECRET_KEY`
- `LLM_PROVIDER`
- `DEEPSEEK_API_KEY`
- `OPENAI_API_KEY`
- `QWEN_API_KEY`
- `VECTOR_STORE_PROVIDER`
- `VECTOR_STORE_PATH`
- `UPLOAD_DIR`
- `CORS_ORIGINS`

## Health Check

```http
GET /api/v1/health
```

Response:

```json
{
  "status": "ok",
  "service": "LifeInbox AI"
}
```

## Tests

```bash
cd backend
pytest
pytest tests/test_auth.py
pytest --cov=app
```

Notes:

- Tests use SQLite in-memory fixtures for speed.
- AI-related tests use mock providers and do not call real model APIs.
- Search tests use the mock embedding path in the test configuration.
