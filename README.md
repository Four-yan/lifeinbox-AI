# LifeInbox AI

LifeInbox AI 是一个面向个人用户的 AI 生活事务智能收件箱，用来统一管理账单、快递通知、订阅扣费、证件到期、合同、预约和普通待办等生活信息。它不是普通的 AI Chat，而是围绕“生活事务录入、结构化提取、提醒生成、标签归档和历史检索”设计的完整应用。

## 项目简介

现实生活中的重要信息经常散落在短信、邮件、截图和文档里，用户很容易忘记还款日、续费日、证件到期日或预约时间。LifeInbox AI 的目标是把这些分散的事务信息收进一个统一入口，并通过 AI 自动完成分类、摘要、字段提取、提醒建议、标签归档和历史检索。

这个项目同时适合作为：

- 个人生活事务管理工具的 MVP
- Python 后端与 AI 应用开发作品集项目

## 核心功能

- 用户注册、登录、JWT 鉴权
- 收件箱条目创建、列表、详情、更新、删除、归档
- 附件上传与本地存储
- AI 分类、摘要、结构化字段提取、风险识别、标签推荐
- Celery + Redis 异步 AI 分析任务
- 自动提醒生成与到期扫描
- 标签管理与 AI 标签同步
- 基于用户私有数据的 RAG 历史检索
- Dashboard 看板统计
- Docker Compose 一键启动完整演示环境

## 技术栈

### 后端

- Python 3.11+
- FastAPI
- SQLAlchemy 2.x
- Alembic
- MySQL / SQLite
- Redis
- Celery
- JWT

### AI

- OpenAI / DeepSeek / Qwen Provider 抽象
- 结构化 Prompt + JSON 输出
- Chroma 向量检索
- 轻量 RAG 检索链路

### 前端

- Vue 3
- Vite
- Element Plus
- Axios
- Pinia
- Vue Router

### 部署

- Docker
- Docker Compose
- Nginx

## Compose 使用矩阵

仓库当前包含两套 Compose：

- 根目录 [docker-compose.yml](/C:/Users/20782/Documents/New%20project%202/docker-compose.yml)
- 后端专用 [backend/docker-compose.yml](/C:/Users/20782/Documents/New%20project%202/backend/docker-compose.yml)

请按下面的矩阵使用，避免跑错环境：

| 场景 | 推荐入口 | 启动内容 | 数据库模式 | 适用场景 |
| --- | --- | --- | --- | --- |
| 本地轻开发 | 不使用 Compose | 本地后端进程 + 前端开发服务器 | SQLite | 日常开发、快速调试 |
| 后端容器开发 | `backend/docker-compose.yml` | Backend、MySQL、Redis、Celery Worker、Celery Beat | MySQL + Redis | 只验证后端容器链路 |
| 完整演示环境 | 根目录 `docker-compose.yml` | Frontend、Nginx、Backend、MySQL、Redis、Celery Worker、Celery Beat | MySQL + Redis | 作品集展示、联调、完整演示 |

推荐规则：

- 日常本地开发优先使用 `backend/.env.local.example` + 本地启动
- 只验证后端容器链路时使用 `backend/docker-compose.yml`
- 完整演示环境始终优先使用根目录 `docker-compose.yml`

## 本地轻开发

### 启动后端

```bash
cd backend
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
copy .env.local.example .env
alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 启动前端

```bash
cd frontend
npm install
npm run dev
```

访问地址：

- 前端：[http://localhost:5173](http://localhost:5173)
- 后端 API：[http://localhost:8000/api/v1](http://localhost:8000/api/v1)
- Swagger：[http://localhost:8000/api/v1/docs](http://localhost:8000/api/v1/docs)

说明：

- 本地轻开发默认使用 SQLite
- 数据库初始化优先使用 Alembic
- `AUTO_CREATE_TABLES` 默认应保持关闭

## 后端容器开发

当你只想验证后端服务、MySQL、Redis 和 Celery，而不需要前端和 Nginx 时，使用 `backend/docker-compose.yml`：

```bash
cd backend
copy .env.docker.example .env
docker compose up -d
docker compose exec backend alembic upgrade head
docker compose logs -f backend
```

这个环境会启动：

- `backend`
- `mysql`
- `redis`
- `celery_worker`
- `celery_beat`

这个环境不会启动：

- `frontend`
- `nginx`

## 完整演示环境

这是最推荐的作品集演示和完整联调环境。

```bash
copy .env.example .env
docker compose build
docker compose up -d
docker compose exec backend alembic upgrade head
docker compose logs -f backend
```

这个环境会启动：

- `frontend`
- `nginx`
- `backend`
- `mysql`
- `redis`
- `celery_worker`
- `celery_beat`

访问地址：

- 应用首页：[http://localhost](http://localhost)
- Swagger：[http://localhost/api/v1/docs](http://localhost/api/v1/docs)

## Celery 统一入口

项目当前正式使用的 Celery 入口为：

```bash
app.tasks.celery_app:celery_app
```

本地命令示例：

```bash
cd backend
celery -A app.tasks.celery_app:celery_app worker --loglevel=info
celery -A app.tasks.celery_app:celery_app beat --loglevel=info
```

## 环境变量

推荐优先使用以下主命名：

- `DATABASE_URL`
- `REDIS_URL`
- `JWT_SECRET_KEY`
- `JWT_ALGORITHM`
- `ACCESS_TOKEN_EXPIRE_MINUTES`
- `LLM_PROVIDER`
- `DEEPSEEK_API_KEY`
- `OPENAI_API_KEY`
- `QWEN_API_KEY`
- `VECTOR_STORE_PROVIDER`
- `VECTOR_STORE_PATH`
- `UPLOAD_DIR`
- `CORS_ORIGINS`
- `AUTO_CREATE_TABLES`

推荐模板：

- 根目录 [.env.example](/C:/Users/20782/Documents/New%20project%202/.env.example)：完整演示环境
- [backend/.env.local.example](/C:/Users/20782/Documents/New%20project%202/backend/.env.local.example)：本地 SQLite 开发
- [backend/.env.docker.example](/C:/Users/20782/Documents/New%20project%202/backend/.env.docker.example)：后端容器开发

## 测试

```bash
cd backend
pytest
pytest tests/test_auth.py
pytest --cov=app
```

## 当前范围

当前已经具备的核心能力：

- Auth with JWT
- Inbox CRUD
- Attachments
- AI classification and structured extraction
- Celery async jobs
- Reminders
- Tags
- Dashboard
- RAG search
- Vue frontend
- Docker deployment

当前仍属于后续规划、不作为已完成能力对外宣称的内容：

- Audit logs
- OCR 深度解析
- Gmail / IMAP 自动同步
- 邮件、短信、Webhook 通知
- 独立管理员后台
- 监控与告警
