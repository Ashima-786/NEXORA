"""NEXORA FastAPI application entrypoint, lifecycle hooks, health checks, and WebSocket."""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Query, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.database import AsyncSessionLocal, get_db, init_db
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging, get_logger
from app.core.redis import redis_manager
from app.dependencies.auth import authenticate_websocket
from app.services.seed_service import seed_system_agents
from app.services.ws_manager import ws_manager

configure_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    logger.info("Starting %s backend (%s)", settings.APP_NAME, settings.APP_ENV)
    await init_db()
    await redis_manager.connect()
    async with AsyncSessionLocal() as db:
        await seed_system_agents(db)
    yield
    await redis_manager.disconnect()
    logger.info("Shutdown complete for %s", settings.APP_NAME)


app = FastAPI(
    title="NEXORA – Autonomous Intelligence Ecosystem API",
    version="1.0.0",
    description="Unified multi-agent orchestration, vector memory, simulation, creation, and secure automation platform.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_exception_handlers(app)
app.include_router(api_router, prefix=settings.API_V1_PREFIX)


@app.get("/health", tags=["System"])
async def health_check(db: AsyncSession = Depends(get_db)) -> dict:
    db_status = "healthy"
    try:
        await db.execute(text("SELECT 1"))
    except Exception as exc:
        db_status = f"error: {exc}"

    return {
        "status": "ok" if db_status == "healthy" else "degraded",
        "service": settings.APP_NAME,
        "database": db_status,
        "database_dialect": "sqlite" if settings.is_sqlite else "postgresql",
        "redis": await redis_manager.health(),
    }


@app.websocket("/ws")
async def websocket_endpoint(
    websocket: WebSocket,
    token: str | None = Query(default=None),
) -> None:
    async with AsyncSessionLocal() as db:
        ctx = await authenticate_websocket(websocket, token=token, db=db)
        if ctx is None:
            return

    await ws_manager.connect(websocket, ctx.organization.id, ctx.user.id)
    try:
        await websocket.send_json(
            {
                "type": "connected",
                "payload": {
                    "user_id": ctx.user.id,
                    "organization_id": ctx.organization.id,
                },
            }
        )
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_json({"type": "pong"})
    except WebSocketDisconnect:
        await ws_manager.disconnect(websocket, ctx.organization.id, ctx.user.id)
    except Exception:
        await ws_manager.disconnect(websocket, ctx.organization.id, ctx.user.id)


_dist_dir = Path(settings.FRONTEND_DIST_DIR).resolve()
if settings.SERVE_FRONTEND and (_dist_dir / "index.html").is_file():
    _assets_dir = _dist_dir / "assets"
    if _assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=str(_assets_dir)), name="frontend-assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    async def serve_spa(full_path: str) -> FileResponse:
        if full_path.startswith(("api/", "ws", "health", "docs", "openapi.json")):
            raise HTTPException(status_code=404, detail="Not found")
        candidate = (_dist_dir / full_path).resolve()
        if full_path and candidate.is_file() and _dist_dir in candidate.parents:
            return FileResponse(str(candidate))
        return FileResponse(str(_dist_dir / "index.html"))
