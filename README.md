# NEXORA – Autonomous Intelligence Ecosystem

> **"Think Beyond. Predict Ahead. Create Without Limits."**

**Live Worldwide Deployment:** https://nexora-w7kv.onrender.com

NEXORA is a modular, multi-tenant, multi-agent AI ecosystem built with **React + TypeScript + Vite + Tailwind + Three.js** on the frontend and **FastAPI + SQLAlchemy 2.0 Async + LangGraph + PostgreSQL/pgvector + Redis + Celery** on the backend.

## Core Workflow

`UNDERSTAND → SIMULATE → PLAN → EXECUTE → VERIFY → LEARN`

All modules share unified Argon2id + JWT rotation authentication, organization-level RBAC isolation, persistent semantic memory, and real-time WebSocket telemetry.

## Project Structure

- `backend/` — FastAPI async API, LangGraph intelligence core, 9 specialized agents, pgvector memory engine, Future Lab deterministic simulation engine, Alembic migrations, Celery worker, Pytest suite.
- `frontend/` — React 18 TypeScript SPA, Tailwind midnight design system, Three.js / React Three Fiber network visualization, Recharts analytics, Vitest & Playwright suites.
- `infrastructure/` — PostgreSQL pgvector initialization SQL and AWS deployment architecture guides.
- `docs/` — System architecture documentation.
- `Dockerfile` — Unified multi-stage production container (React SPA + FastAPI).
- `render.yaml` / `railway.json` — One-click 24/7 cloud deployment blueprints.
- `docker-compose.yml` — Full-stack orchestration (PostgreSQL pgvector, Redis, FastAPI backend, Celery worker, Nginx + React frontend).

## Local Zero-Docker Development

### 1. Environment Configuration
Copy `.env.example` to `.env` in `E:\NEXORA` and set `SECRET_KEY`.
Optional AI provider keys (`GEMINI_API_KEY`, `OPENAI_API_KEY`, `OLLAMA_BASE_URL`) can also be configured via the **Settings → AI Providers** UI.

### 2. Backend Startup (Port 8000)
```powershell
cd E:\NEXORA\backend
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

### 3. Frontend Startup (Port 5173)
```powershell
cd E:\NEXORA\frontend
npm run dev
```

## Docker Compose (PostgreSQL + pgvector + Redis + Celery)

```bash
cp .env.example .env
docker compose up --build -d
```

Database migrations run automatically on backend container startup (`alembic upgrade head`).

## Testing

### Backend (Pytest + HTTPX)
```powershell
cd E:\NEXORA\backend
.\.venv\Scripts\python.exe -m pytest -v
```

### Frontend (Vitest + TypeScript Build)
```powershell
cd E:\NEXORA\frontend
npm test
npm run build
```

### End-to-End (Playwright)
Start backend (`8000`) and frontend (`5173`), then run:
```powershell
cd E:\NEXORA\frontend
npx playwright test
```
