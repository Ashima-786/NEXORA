# NEXORA – Autonomous Intelligence Ecosystem

> **"Think Beyond. Predict Ahead. Create Without Limits."**

**Live Worldwide Deployment:** https://nexora-w7kv.onrender.com

NEXORA is a modular, multi-tenant, multi-agent AI ecosystem—not an ordinary chatbot. It understands user objectives, coordinates 9 specialized AI agents through a structured LangGraph pipeline, manages persistent vector memory, runs mathematical scenario simulations, generates downloadable digital products, conducts evidence-grounded research, and executes human-confirmed automation workflows.

---

## What NEXORA Does

### Core Intelligence Workflow
Every request passes through a unified 6-stage state pipeline:

`UNDERSTAND → SIMULATE → PLAN → EXECUTE → VERIFY → LEARN`

All modules share unified **Argon2id + JWT rotation authentication**, **organization-level RBAC tenant isolation**, **persistent semantic memory**, and **real-time WebSocket telemetry**.

### Key Workspaces & Capabilities
1. **Command Center (`/dashboard`)**
   - Personalized briefing, interactive command bar (with Web Speech voice input where supported), active/completed task tracking, token usage charts, notifications, and quick actions.
2. **NEXORA Intelligence Chat (`/intelligence`)**
   - Multi-conversation AI workspace with **LangGraph multi-agent orchestration** (`auto`, `sequential`, `parallel`, `single`), **Live SSE Streaming**, document uploads for context grounding, optional human approval checkpoints, and explicit verification status badges.
3. **Agent Universe (`/agents`)**
   - Manage, configure, inspect execution history, and dispatch tasks across **9 specialized agents**:
     - **Personal Intelligence Agent** – Goal decomposition & authorized personal context synthesis
     - **Research Agent** – Structured investigation & source collection
     - **Coding Agent** – Code generation, debugging & test strategies
     - **Planning Agent** – Milestone roadmaps & execution sequencing
     - **Prediction Agent** – Multi-variable scenario analysis & uncertainty scoring
     - **Knowledge Agent** – Semantic retrieval & knowledge graph linking
     - **Automation Agent** – Trigger-action workflow orchestration with safety gates
     - **Security Agent** – Audit log analysis, permission review & threat posture
     - **Verification Agent** – Claim checking, requirement validation & gap detection
4. **Digital Memory Universe (`/memory`)**
   - Store, edit, delete, and semantically search **Personal**, **Project**, **Conversation**, and **Document** memories, upload documents into chunked vector embeddings (`pgvector` on PostgreSQL / JSON cosine fallback on SQLite), and explore an **interactive Knowledge Graph**.
5. **Future Lab (`/future-lab`)**
   - Configure assumptions and quantitative parameters to generate **Baseline**, **Optimistic**, **Conservative**, and **Stress** projections with interactive Recharts visualizations, risk scores, confidence bands, AI-assisted interpretation kept separate from deterministic math, and downloadable **Markdown reports**.
6. **Creation Studio (`/creation-studio`)**
   - Generate multi-file websites, application architectures, code modules, documentation, reports, workflows, and project plans—viewable in-app and downloadable as **.zip archives** (with honest `not_deployed` status tracking).
7. **Research Universe (`/research`)**
   - Multi-step investigation combining retrieved workspace documents/memories with separated AI interpretation, fact-check notes, confidence scoring, and downloadable Markdown reports.
8. **Automation Hub (`/automation`)**
   - Create trigger-action workflows, assign agents, enable/disable runs, inspect step-by-step execution logs, retry failed runs, and enforce **explicit human confirmation** before sensitive actions (such as sending emails, modifying external accounts, or deleting files).
9. **Security Center & Settings (`/security`, `/settings`)**
   - View login history, active sessions (with remote revocation), organization audit logs, RBAC member & role management, workspace switching, subscription tier controls, and **provider-independent AI configuration** (**Google Gemini**, **OpenAI**, and local **Ollama**) with Fernet-encrypted API key storage. When no AI provider is configured, NEXORA remains usable and displays clear configuration notices instead of fabricating AI outputs.

---

## Technology Stack

- **Frontend**: React 18, TypeScript, Vite, Tailwind CSS, Framer Motion, Three.js / React Three Fiber, Lucide React, TanStack Query, Zustand, React Router, Axios, Recharts
- **Backend**: Python 3.12+, FastAPI, SQLAlchemy 2.0 Async, Pydantic v2, Alembic, PostgreSQL + `pgvector` (with `aiosqlite` zero-Docker local fallback), Redis + Celery (with DB-backed local fallback), LangChain, LangGraph, PyJWT, Argon2id, WebSockets
- **Testing & Infra**: Pytest, HTTPX, Vitest, React Testing Library, Playwright, Docker, Docker Compose, Render (`render.yaml`), Railway (`railway.json`), AWS ECS/RDS/ElastiCache blueprint

---

## Project Structure

- `backend/` — FastAPI async API, LangGraph intelligence core, 9 specialized agents, `pgvector` memory engine, Future Lab deterministic simulation engine, Alembic migrations, Celery worker, Pytest suite.
- `frontend/` — React 18 TypeScript SPA, Tailwind midnight design system, Three.js network visualization, Recharts analytics, Vitest & Playwright suites.
- `infrastructure/` — PostgreSQL `pgvector` initialization SQL and AWS deployment architecture guides.
- `docs/` — System architecture documentation ([ARCHITECTURE.md](docs/ARCHITECTURE.md)).
- `Dockerfile` — Unified multi-stage production container (React SPA + FastAPI).
- `render.yaml` / `railway.json` — One-click 24/7 cloud deployment blueprints.
- `docker-compose.yml` — Full-stack orchestration (PostgreSQL `pgvector`, Redis, FastAPI backend, Celery worker, Nginx + React frontend).

---

## Local Zero-Docker Development

### 1. Environment Configuration
Copy `.env.example` to `.env` and set `SECRET_KEY`.
Optional AI provider credentials (`GEMINI_API_KEY`, `OPENAI_API_KEY`, `OLLAMA_BASE_URL`) can also be configured inside **Settings → AI Provider Configuration**.

### 2. Backend Startup (Port 8000)
```powershell
cd backend
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

### 3. Frontend Startup (Port 5173)
```powershell
cd frontend
npm run dev
```

*(Or run `.\start-nexora.ps1` from the repository root on Windows to launch both servers together.)*

---

## Docker Compose (PostgreSQL + pgvector + Redis + Celery)

```bash
cp .env.example .env
docker compose up --build -d
```

Database migrations run automatically on backend container startup (`alembic upgrade head`).

---

## Testing

### Backend (Pytest + HTTPX)
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

### Frontend (Vitest + TypeScript Build)
```powershell
cd frontend
npm test
npm run build
```

### End-to-End (Playwright)
Start backend (`8000`) and frontend (`5173`), then run:
```powershell
cd frontend
npx playwright test
```
